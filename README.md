# Forest carbon monitoring

**Version 1.6.0 · 28 December 2026 · Chenchen Wang**

[Software collection](https://doi.org/10.5281/zenodo.24837554) · [Preprint collection](https://doi.org/10.5281/zenodo.24837438) · [Data dictionary](DATA_MANIFEST.md) · [Original sources](DATA_SOURCES.md)

The distribution is identified by the archive forest-carbon-physics-distillation-mrv-v1.6.0.zip and the accompanying release checksums. The collection identifiers span versions. The intended repository tag is v1.6.0.

## Changes in this release

- Figure 1 opens the paper with a global sampling map and the physics-factorized architecture.
- Figure 2 clarifies the continental transfer comparison and accounts for NEON spatial overlap at radii of 50–250 km.
- Supplementary Note S3 and Figure S2 present the gain-source ablations and Shapley decomposition. The Discussion interprets their implications.
- Supplementary Note S18 and Tables S20–S21 add Xishuangbanna EUDR pair-level screening (999/1,529 inversions with GEDI L4A and 283/1,529 with M4) and the La Selva VM0047 v1.1 dynamic control-pool stress test.

## Offline replay

Use Python 3.11 with the dependencies listed in requirements.txt. From this directory run

    python -B -m pytest -p no:cacheprovider -q
    python -B scripts/run_benchmark_verification.py
    python -B scripts/replay_matched.py

The default verifier checks 48 input digests and 123 numerical benchmarks. The separate replay estimates matched effects and refits the 708-record trajectory correction. Tests also reconstruct the 409 regional summaries from unit losses. The 337 historical training checks refer to a different analysis. Reproducing the original neural training or satellite extraction requires external inputs.

The figures directory contains 16 single-page vector PDFs at 159.20 mm. Error bars and line patterns are defined in their respective captions. Figures 7 and 9 use standing-stock proxies.

MIT terms apply to code and tests. CC-BY-4.0 applies to original derived data and figures. Original datasets remain subject to the terms of their providers.
