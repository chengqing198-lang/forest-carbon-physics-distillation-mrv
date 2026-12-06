# Forest carbon physics-factorized distillation and MRV Pareto frontier replication

This package reproduces Chenchen Wang’s forest carbon monitoring benchmarks. Lidar teaches a model of canopy structure. A small field sample estimates the local relationship between that structure and dry biomass. The analysis compares the cost of improving a landscape inventory with the value of measuring a change in stock or crediting avoided forest loss.

- **Preprint (Zenodo Concept DOI)**: [10.5281/zenodo.24837438](https://doi.org/10.5281/zenodo.24837438)
- **Software archive (Zenodo Concept DOI)**: [10.5281/zenodo.24837554](https://doi.org/10.5281/zenodo.24837554)

![Monitoring cost, landscape carbon certainty and standing-stock retention at 1,000 ha](figures/Figure_6_MRV_Technology_Cost_Certainty_Pareto.png)
*Figure 6. Monitoring cost, landscape certainty and standing-stock retention across 14 monitoring technology families (216 designs, 37 Pareto-optimal knots) at 1,000 ha, with the observed lifetime MRV cost interquartile range (USD 0.83–33.75 ha⁻¹, median USD 12.07 ha⁻¹).*

## Release notes for v1.1.0 · 2026-12-06

- Added the GCA20 independent canopy-height comparison across 20 landscapes on six continents. Median cover-gated R² rose from 0.514 at 10 m to 0.796 at 250 m. Median relative RMSE fell from 63.1% to 37.9%. At 30 m the four unseen European landscapes had median cover-gated R² of 0.799. The ungated model reached 0.900 at BavarianForest.
- Added tests for the 15 km spherical exclusion around evaluation landscapes and for four-patch calibration at RioJari, where median held-out relative RMSE fell from 58.68% to 25.93%.
- Added covariance-aware landscape error curves. At 100,000 ha the pan-tropical model gave 1,247.76 times the independent-cell standard error. Four local plots lowered the matched tropical country bias floor from 87.73 to 55.34 Mg/ha. With shrinkage, the matched site floor in leave-one-domain-out validation fell from 58.63 to 49.45 Mg/ha.
- Added continuous cost–retained-share comparisons for project areas of 50–500,000 ha. At USD 1,500 per plot, the four-plot physics design was on the frontier over (740.74, 24,000) ha and the targeted 25% strip with four plots over (592.59, 1,055.72) ha. Endpoint values are rounded, and both intervals are open. Sharing four plots among ten 50 ha projects lowered the modeled budget from USD 120.25 to 12.25 per hectare. Shared-calibration accuracy remains untested.
- Updated Figure 8 and added Figures 9, 10, S1 and S2 in PDF and PNG. The data manifest identifies the external canopy atlas, the omitted patch table and the inputs for offline verification. [Data manifest](DATA_MANIFEST.md)

## Reproduce the results

Use Python 3.11 or later. From the repository root, run:

```sh
pip install -r requirements.txt
python -m pytest
python scripts/run_benchmark_verification.py
```

The default verification uses the summary inputs in `data/`. The verifier checks their release digests, recalculates the benchmarks and prints a JSON result. A changed input or failed numerical comparison produces a nonzero exit status. The calculations run on CPU, offline. The full patch table can also be checked with the optional command in the data manifest.

## Headline benchmarks

| Measurement | Reproduced result |
|---|---|
| Five-continent structural supervision | 239,189 lidar cells. Zero-shot tropical biomass RMSE across all 637 natural plots is 118.55 Mg ha⁻¹; four-plot country calibration across 12 eligible countries (619 plots; 571 withheld plots per draw, uncalibrated RMSE 116.37 Mg ha⁻¹) gives withheld RMSE of 107.66 Mg ha⁻¹ (107.665 at three decimal places). |
| North American transfer | 804 plots across 16 ecological domains and 31 sites. Domain-held-out ensemble RMSE 122.11 Mg ha⁻¹; site-held-out residual network and ensemble RMSEs 114.88 and 116.47 Mg ha⁻¹. |
| Survey design at 1,000 ha | 14 technologies, 216 designs, 37 frontier knots. Field-only four-plot, aerial stereo and uncalibrated full-airborne designs cost 42.15, 10.19 and 5.63 times the linearly interpolated equal-certainty cost. |
| Matched-cost airborne targeting | Selecting the most uncertain quarter gives USD 164.39 and 192.42 ha⁻¹ more value than random strips in the four- and five-continent archives. |
| Demographic closure and repeat density | Across 720,094 intervals, mean absolute dry-biomass closure error is 5.37 × 10⁻¹⁵ Mg ha⁻¹ yr⁻¹. Across 418 repeat plots, absolute log wood-density drift has a median of 0.00344 and a 90th percentile of 0.02846. |
| La Selva change | Across 18 plots and 351 matched plot-years, annualized held-out RMSE is 4.35, 2.94, 2.31, 1.73, 1.26, 1.07 and 0.97 Mg ha⁻¹ yr⁻¹ at 1, 2, 3, 5, 8, 10 and 15 years. Across 2,451 repeat pole pairs, single-reading precision is 0.260 m and the two-census capped-pole floor is 0.559 Mg ha⁻¹ under independent errors. |
| REDD+ monitoring | 52 projects, 152,969 net avoided hectares, 90.91 MtCO₂e positive project-level volume. Four plots plus satellite structure cost USD 2.69M and retain 77.96 or 59.38 MtCO₂e for 0.099% of gross value at USD 30 per tonne. |
| Observed expenditure | 186 transaction-cost records from 31 studies, median USD 1.097/tCO₂e (1.10 at two decimal places). For 137 explicit MRV observations the median is USD 0.697/tCO₂e (0.70 at two decimal places), and across 83 per-hectare MRV records the median is USD 12.07/ha (2022 dollars). |
| Study-cluster price sensitivity | Field-only four-plot, aerial stereo and uncalibrated full-airborne designs are dominated in 99.75%, 93.25% and 87.20% of 2,000 draws, with median cost ratios of 40.46, 13.52 and 6.56 against the cheapest design reaching at least the same certainty. |

Bootstrapped excess-cost ratios use the cheapest observed design reaching at least the same certainty. The deterministic ratios interpolate between adjacent frontier knots in linear cost.

The REDD+ replay starts with project-level synthetic and observed forest loss. Its positive-part volume differs from Tang et al.’s published 48-project issuance comparison. ART TREES 2.0 is jurisdictional. Verra VM0047 covers afforestation, reforestation and revegetation. The transferred uncertainty schedules describe single-campaign scenarios. Reported lifetime expenditures and modeled campaign costs have different accounting periods.

## Repository layout

| Directory | Contents |
|---|---|
| `src/` | Allometry, local calibration, design-based variance, geographic conformal intervals, uncertainty deductions, Pareto analysis and empirical estimators for landscape error and canopy transfer |
| `data/` | Derived predictions, plot-year observations, project summaries, cost observations, performance tables and numerical references |
| `figures/` | Graphical abstract, ten main figures and two supplementary figures in PDF, with PNGs for Figures 6, 8–10, S1 and S2 |
| `scripts/` | Offline numerical verifier |
| `tests/` | Estimator, benchmark and release-content tests |

The bundled tables support recalculation from held-out predictions, precomputed project counterfactuals, and biome sufficient statistics. The 720,094 individual inventory intervals, donor workbooks, original lidar cells and neural-network training weights are outside this summary-level release. Upstream identifiers, licenses and raw-data access are in [DATA_SOURCES.md](DATA_SOURCES.md).

## Citation and licensing

Cite the software release using [CITATION.cff](CITATION.cff). The preprint and the archived software release receive separate DOIs on deposit. Code and tests carry the MIT license. Author-created summary tables, figures and documentation carry CC BY 4.0. Upstream data retain their original terms. [License](LICENSE)

Chenchen Wang · wangchengzhi22@mails.ucas.ac.cn · [ORCID 0009-0005-4884-3861](https://orcid.org/0009-0005-4884-3861)
