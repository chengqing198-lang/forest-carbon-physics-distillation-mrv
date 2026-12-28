# Replication data manifest

**v1.4.0 · 2026-12-18** · Chenchen Wang

The default verifier uses 46 data inputs. `data/reference_benchmarks.json` records their SHA-256 digests after CRLF-to-LF normalization and the numerical tolerance for each reported result. All canopy heights are in metres. Biomass is in Mg of dry aboveground biomass per hectare.

## GCA20 canopy transfer

| File in `data/` | Contents |
|---|---|
| `gca20_cross_scale_metrics.csv` | 2,860 site–model–scale records for mean canopy height, covering 20 landscapes at 13 scales from 10 to 250 m. R² is squared correlation. Relative RMSE is a fraction of mean observed height. |
| `gca20_cross_scale_p95_metrics.csv` | 840 records for 95th-percentile canopy height at six scales. |
| `gca20_across_site_summary.csv` | 132 comparisons of landscape means and standard deviations at 30 m. Pixel counts supply the weights. Single-site correlations are undefined. |
| `gca20_sparse_calibration.csv` | 80 site-by-calibration-size records. Before and after metrics use held-out patches. At RioJari the four-patch comparison uses 200 draws and 3,857 test patches per draw. |
| `GCA20_BENCHMARK_SUMMARY.json` | Cohort membership, within-site and across-site results, support checks, external baseline exclusion and 95 aggregated Voronoi comparisons. |
| `GCA20_FIREWALL_RECEIPT.json` | Training exclusions and nearest retained great-circle distances by landscape and population. The spherical radius was 6,371,008.8 m. The 15 km rule retained 234,442 of 239,189 lidar cells and 756 of 804 NEON plots. |

The European transfer group comprises BavarianForest, Hoydedata, Sila and LaGomera under the atlas grouping used in the analysis. Within-landscape cor², across-landscape squared correlation and 95th-percentile canopy height have separate columns or tables.

### Provenance of the full 1 km Voronoi comparison

Fabian Fischer’s *Code and materials for: A global atlas of 3D woody ecosystem structure* supplies the original canopy-height maps, airborne reference data, patch geometries and external baseline tables in `casestudy_globalCHM.zip`. Site directories under `casestudy_globalCHM/data/<site>/` contain the `*_voronoi1km.shp` geometry and its sidecars, plus `chms_pred_1km.csv`. The atlas and its accompanying paper provide the upstream inputs for the derived comparison. [Atlas materials](https://doi.org/10.5281/zenodo.22177606) · [Fischer et al.](https://doi.org/10.1038/s41559-026-03218-8)

The study-derived `gca20_voronoi1km_metrics.csv` is a separate 9,041,556-byte file with 49,870 data rows, 931 site–patch identifiers, 20 landscapes and five resolutions (10, 20, 30, 50 and 100 m). Its exact-file SHA-256 is `62965f0134d32af7b21c13f36adec6dbce80a62748f779564055b68c646d16ee`. The release includes its summary. The full derived table and raw rasters are omitted to keep the software download small.

Unprefixed metrics apply the atlas 1 m polygon crop and mask. The `center_*` fields assign 10 m pixel centres to polygons for the learned mean-height models. The 122 measured BavarianForest polygons remain in the learned-model results. Its supplied external baseline table duplicates NormanbyRiver and contains 33 patch IDs. The exclusion applies to 495 flagged rows (33 IDs × five resolutions × three external maps: Lang, Potapov and Tolan). Within-landscape cross-scale results for BavarianForest use an independent table.

With a copy of the full derived CSV, run the following additional offline check. It removes the flagged external rows, averages patches within site, and then gives each site equal weight. It compares the 95 results for both supports with the archived values, allowing for the CSV’s six significant digits.

```sh
python scripts/run_benchmark_verification.py --voronoi-csv gca20_voronoi1km_metrics.csv
```

## Spatial aggregation and monitoring costs

| File in `data/` | Contents |
|---|---|
| `multiscale_aggregation_curves.csv` | 504 records with nominal and effective support, systematic and spatial variance, modeled RMSE and independent-cell standard error. |
| `multiscale_error_decomposition.csv` | 152 decompositions by cohort, design, target support, response units and geographic grouping. Matched four-plot comparisons use the same disjoint targets. |
| `multiscale_mrv_pareto_grid.csv` | 5,184 rows covering 216 designs, eight areas and three plot prices. The verifier derives continuous cost–share intervals from fixed acquisition rates and area-dependent plot charges. |
| `multiscale_smallholder_pooling.csv` | 24 four-plot budget scenarios, including individual campaigns and ten projects sharing one campaign. |
| `MULTISCALE_AGGREGATION_SUMMARY.json` | Cohort descriptions, calibration contrasts, height and residual variogram fits, confidence checks, frontier intervals and project economics. |

At 100,000 ha the false-precision ratio compares covariance-aware modeled RMSE with the standard error obtained from independent nominal cells. The matched floor comparison scores 571 disjoint tropical targets per draw or 680 disjoint NEON targets under domain holdout. The 187,972,999 height pairs measure spatial structure in observed canopy height. Biomass error curves use separate residual covariance fits.

The normalized input digests in reference_benchmarks.json identify these exports. Source digests describe upstream records separately.

## Previously released inputs

| Benchmarks | Files in `data/` |
|---|---|
| Model scaling, transfer and coverage | `five_continent_scaling.csv`, `holdout_predictions.csv`, `tropical_predictions.csv`, `strip_predictions.csv`, `conformal_coverage.csv` |
| Survey design and observed expenditure | `mrv_14tech_216designs_matrix.csv`, `pareto_dominance_bootstrap.csv`, `cost_observations.csv`, `transaction_mrv_costs_summary.csv` |
| Forest demography and time series | `global_demography_biome_closure.csv`, `temporal_418_repeat_plots.csv`, `plantation_8yr_trajectories.csv`, `laselva_plot_years.csv`, `laselva_horizon_metrics.csv`, `laselva_repeat_precision.csv` |
| Avoided forest loss | `redd52_project_summary.csv`, `redd52_regime_portfolio_summary.csv` |

The code and tests use the MIT license. Author-created tables, figures and documentation use CC BY 4.0. Source datasets retain their providers’ terms. Identifiers and access conditions for the earlier inputs are listed separately. [Data sources](DATA_SOURCES.md) · [License](LICENSE)


## Geographic exclusions and calibration functional-form sensitivity tables

| File in `data/` | Contents |
|---|---|
| `trajectory_dedup_metrics.csv` | Deduplicated single-China 8-year trajectory metrics (`N = 708` total, `637` natural, `71` managed, `17` young). |
| `neon_wd_covariance_counterfactual.csv` | NEON-31 between-site vs within-site wood-density covariance decomposition (`98.43%` between sites) and satellite-only EO counterfactuals. |
| `tropical_k4_new_site_audit.csv` | Pan-tropical four-plot country calibration paired with unrepresented site IDs (`107.665` vs `106.402 Mg ha⁻¹`). |
| `frontier_gca20_metric_temporal_gates.csv` | Contemporaneous high-pulse (`n = 14`) canopy-height metrics (`cor²`, strict predictive `R²`, bias share) and all-20 cross-scale predictive `R²`. |
| `frontier_gca20_voronoi_geographic_cal.csv` | Common-support 1 km Voronoi cells (`n = 789`, 19 landscapes) and 2 km / 3 km geographic half-split four-cell calibration. |
| `frontier_biomass_strict_gates.csv` | Joint measurement-gated NEON (`n = 650`) and pan-tropical (`n = 59`) biomass audits, strict four-distinct-site `k = 4` transfer, and repeat-plot opening-density alignment. |
| `calibration_review_gca20_height.csv` | 1 km height comparison of pure multiplicative (`M1`), LOLO ridge-shrunk affine, and unit-invariant zero-preserving power-law calibrators (plus metre-to-centimetre unit drift). |
| `calibration_review_bareground_10m.csv` | 10 m showcase pixel bare-ground (`ALS < 0.5 m`) false-tree inflation audit across six calibrators and 36 model-direction cases. |
| `calibration_review_biomass_conservation.csv` | Cross-task biomass calibration (`Tropical` plot-draw & strict four-site unseen; `NEON-31` `k = 4`) quantifying zero-stock conservation (`51.95%` affine violation) and NEON degradation. |

## Matched analyses in v1.4.0

| File | Variables and interpretation |
| --- | --- |
| country_information.csv | Natural plots in draw order. coord groups identical coordinates. record_density marks the 452 local FOS inputs. EO_ZeroShot, Regional, TraitPrior, M2 and M4 give biomass predictions in Mg ha⁻¹. |
| trajectory_keys.csv | Join on plotID to plantation_8yr_trajectories.csv. retained selects 708 of 712 labeled records from 715 trajectories. coord identifies 704 scored locations. velocity is mean annual embedding displacement. |
| subtaskA_unit_loso_424.csv | One unit per model, cohort, donor mode, prior and regime. Bias is prediction minus reference. Mean bias is signed across assessment plots and draws. |
| subtaskA_region_regime_424.csv | Plot-weighted error summaries for 409 configurations. Pool squared errors with eval_n_per_draw weights. |
| subtaskA_indomalaya_gate_424.csv | 82 cross-unit configurations in four realms. strict_R_nt_decision uses the maximum stratum risk. decision allows the separate shrinkage sensitivity. WD_gap_available indicates whether a management comparison exists. |
| campaign_contrasts.csv | USD per hectare for 72 scenarios. Positive gains indicate lower loss. M3 and ALS proxy columns compare 20 plots with zero. |
| group_coverage.csv | Hit counts and percentages at nominal 90% by held-out group. |
| isolated_domain_control.csv | Independent log-ridge comparator. Cyclic calibration domains, predictions, interval half-width and coverage per plot. |
| v1_4_0_audit_addendum.json | Cohort definitions, signed scenario volumes, panel sensitivities and admission diagnostics. The row indices refer to CSV rows including the header. |

The legacy benchmark names are mapped by their SHA-256 identifiers in benchmark_key_map.json. Dataset names now describe the tropical cohort. Project CSV columns carrying historical accounting labels refer to modeled standing-stock sensitivities wherever the source is a scenario. No registry decision is inferred.

## Version 1.6.0 audit summaries

- `data/case2_eudr_laselva_vm0047.json` gives the exact Xishuangbanna pair-level screening statistics by acquisition cutoff and the La Selva dynamic control-pool placebo and rubber-admixture results for Supplementary Note S18 and Tables S20–S21.
- `data/v1_6_0_spatial_and_ablation_audit.json` gives NEON fold overlap at 50–250 km, the audited gain-source RMSE comparisons, and the plot- and site-level Shapley density shares for Figures 2 and S2.
