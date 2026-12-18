# Forest carbon monitoring

**Version 1.4.0 · 18 December 2026 · Chenchen Wang**

[Software collection](https://doi.org/10.5281/zenodo.24837554) · [Preprint collection](https://doi.org/10.5281/zenodo.24837438) · [Data dictionary](DATA_MANIFEST.md) · [Original sources](DATA_SOURCES.md)

The distribution is identified by the archive forest-carbon-physics-distillation-mrv-v1.4.0.zip and the accompanying release checksums. The collection identifiers span versions. The intended repository tag is v1.4.0.

## Changes in this release

- Compare satellite-only, regional fallback and field-informed biomass estimates on identical targets. TraitPrior uses local density from 452 of 455 FOS natural records. With four plots per country the three errors were 115.925, 112.405 and 107.665 Mg ha⁻¹. The matched country RMS bias reduction was 36.9% for EO and 26.8% for TraitPrior.
- Separate plot selection within 57 units from borrowing across 125 units. None of 82 cross-unit configurations passed the strict admission rule. The cost-sharing scenario describes expenditure only.
- Compare paired survey costs, median squared correlations and predictive R². The 52-project signed estimate was 73.66 MtCO₂e. On a fixed 90.91 MtCO₂e positive base the VM0047-shaped standing-stock proxy increments were 26.33 within the ensemble and 44.91 MtCO₂e after changing both model and sampling. These quantities do not estimate issuance.

## Offline replay

Use Python 3.11 with the dependencies listed in requirements.txt. From this directory run

    python -B -m pytest -p no:cacheprovider -q
    python -B scripts/run_benchmark_verification.py
    python -B scripts/replay_matched.py

The default verifier checks 46 input digests (37 legacy inputs plus 9 additions) and 123 numerical benchmarks. The separate replay estimates matched effects and refits the 708-record trajectory correction. Tests also reconstruct the 409 regional summaries from unit losses. The 337 historical training checks refer to a different analysis. Reproducing the original neural training or satellite extraction requires external inputs. The 76 DOI-bearing references and the rubber-map identifier account for 77 DOI strings. The software collection DOI brings the main document to 78.

The figures directory contains 15 single-page PDFs at 159.20 mm. Error bars and line patterns are defined in their respective captions. Figures 7 and 9 use standing-stock proxies.

MIT terms apply to the software. Original datasets remain subject to the terms of their providers.
