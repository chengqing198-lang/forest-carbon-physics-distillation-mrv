"""Reproduce matched assessment, country floors and trajectory refit from frozen inputs."""
from pathlib import Path
from collections import defaultdict
import numpy as np
import pandas as pd

DATA=Path(__file__).resolve().parents[1]/"data"

def rmse(e):
    return np.mean(e**2)**.5

def draws(df,model,rng,full=False,comparator=None):
    """Replay original permutation stream. Add paired zero-shot, coordinate and management-unit exclusions."""
    groups=[g for _,g in df.groupby('country')]
    sizes=[len(g) for g in groups]
    packs=[]
    for g in groups:
        code=lambda a:pd.factorize(a)[0]
        packs.append((g.AGB_true_Mgha.to_numpy(),g[model].to_numpy(),code(g.siteID),
            code(g.siteID.str.replace(r'^(FOS_[^-]+)-\d+$',r'\1',regex=True)),code(g.coord),
            g[comparator or model].to_numpy()))
    for k in ([1,2,4,6,8] if full else [1,2,4]):
        if k!=4:
            for _ in range(200):
                for n in sizes:
                    if n>k+1:rng.permutation(n)
            continue
        vals=[]
        for _ in range(200):
            blocks=[]
            for obs,pred,site,unit,coord,ref in packs:
                if len(obs)<6:continue
                perm=rng.permutation(len(obs))
                a,b=perm[:4],perm[4:]
                coeff=np.exp(np.mean(np.log(obs[a])-np.log(pred[a]))).clip(.35,3)
                present=lambda ar:(ar[b,None]==ar[a]).any(axis=1)
                blocks.append(np.column_stack([pred[b]-obs[b],coeff*pred[b]-obs[b],present(site),present(unit),present(coord),ref[b]-obs[b]]))
            e=np.vstack(blocks)
            fresh=e[e[:,2]==0]
            clean=e[(e[:,3]+e[:,4])==0]
            vals.append([len(e),rmse(e[:,0]),rmse(e[:,1]),abs(e[:,1]).mean(),len(fresh),rmse(fresh[:,0]) if len(fresh) else 0,
                rmse(fresh[:,1]) if len(fresh) else 0,100*e[:,2].mean(),len(clean),rmse(clean[:,1]) if len(clean) else 0,
                sum(fresh[:,4]),sum(e[:,4]),rmse(clean[:,0]) if len(clean) else 0,
                rmse(fresh[fresh[:,4]==0,1]) if sum(fresh[:,4]==0) else 0,abs(e[:,5]).mean(),abs(e[:,0]).mean()])
    a=pd.DataFrame(vals,columns='n zero k4 mae fresh_n fresh_zero fresh_k4 shared_pct independent_n independent_k4 fresh_coord_overlap coord_overlap independent_zero coord_clean_fresh matched_ref_mae matched_zero_mae'.split())
    a.loc[a.fresh_n==0,['fresh_zero','fresh_k4']]=np.nan
    a.loc[a.independent_n==0,['independent_zero','independent_k4']]=np.nan
    return {**a.mean().dropna().to_dict(),'draws_with_coord_leak':int((a.fresh_coord_overlap>0).sum()),
            'draws_with_any_coord_overlap':int((a.coord_overlap>0).sum()),'k4_sd':a.k4.std(ddof=0)}
def floors(df):
    g=df.sort_values('plotID')
    rng=np.random.default_rng(61804)
    floor=defaultdict(list)
    out={}
    for _,x in g.groupby('country'):
        order=np.array([rng.permutation(len(x)) for _ in range(1000)])
        if len(x)<6:continue
        tr,te=order[:,:4],order[:,4:]
        y=x.AGB_true_Mgha.to_numpy()
        for tag in ['EO_ZeroShot','TraitPrior']:
            p=x[tag].to_numpy()
            c=np.clip(np.exp(np.log(y[tr]/p[tr]).mean(axis=1)),.35,3.)
            for k,factor in [(0,np.ones(1000)),(4,c)]:
                avg=np.mean(p[te]*factor[:,None]-y[te],axis=1)
                floor[tag+str(k)].append((len(x)-4,np.mean(avg**2)))
    for tag,records in floor.items():
        w,v=zip(*records)
        out[tag]=np.sqrt(np.average(v,weights=w))
    return out

def paired():
    g=pd.read_csv(DATA/'country_information.csv',float_precision='round_trip')
    arms={k:draws(g,k,np.random.default_rng(42)) for k in ('EO_ZeroShot','Regional','TraitPrior')}
    rng=np.random.default_rng(42)
    values=[]
    for name,frame in g.groupby('realm'):
        v=draws(frame,'M4',rng,True,'M2')
        values.append([(v['matched_ref_mae']-v['mae'])*51.7-6.25,(v['matched_zero_mae']-v['mae'])*51.7-6])
    return arms,floors(g),values

def refit():
    from sklearn.model_selection import LeaveOneGroupOut
    from sklearn.linear_model import RidgeCV
    from sklearn.impute import SimpleImputer
    from sklearn.pipeline import make_pipeline
    from sklearn.preprocessing import StandardScaler
    frame=pd.read_csv(DATA/'plantation_8yr_trajectories.csv',float_precision='round_trip')
    g=frame.merge(pd.read_csv(DATA/'trajectory_keys.csv',float_precision='round_trip'),on='plotID',validate='1:1')
    assert [len(g),sum(g.AGB_true_Mgha>0),sum(g.retained),g.loc[g.retained,'coord'].nunique()]==[715,712,708,704]
    g=g[g.retained]
    country=g.held_out_country
    velocity=g.velocity
    x = np.c_[g.d_lnH_dt_yr, np.maximum(g.d_lnH_dt_yr, 0), g.d_lnFc_dt_yr, g.lnH_range_8yr,
              velocity, g.lnH_2021, g.lnFc_2021]
    y, static = g.AGB_true_Mgha.to_numpy(), g.static_pred_AGB_Mgha.to_numpy()
    managed = g.cohort_group.str.contains("Plantation|Chronosequence").to_numpy()
    young = managed & g.stand_age_yr.between(0, 12, inclusive="right").to_numpy()
    pred = np.full(len(g), np.nan)
    for train, test in LeaveOneGroupOut().split(x, groups=country):
        model = make_pipeline(SimpleImputer(strategy="median", keep_empty_features=True),
                              StandardScaler(), RidgeCV(alphas=np.logspace(-1, 4, 30)))
        model.fit(x[train], np.log(y[train]/static[train]), ridgecv__sample_weight=np.where(managed[train], 4., 1.))
        pred[test] = static[test] * np.exp(model.predict(x[test]).clip(-.95, .65))
    np.testing.assert_allclose(pred,g.trajectory_pred_AGB_Mgha,atol=1e-6,rtol=1e-7)
    return rmse(pred-y)

if __name__=="__main__":
    print(paired(),refit())
