# Technology screening and capacity analysis software

Software developed by Antonio Clim for *Technology Measurement and the Limits of Capacity Substitution in Firm Screening*. The latest archived software release is **1.2.0**, published on 28 November 2026: [version DOI](https://doi.org/10.5281/zenodo.24607471) · [GitHub release](https://github.com/antonioclim/technology-screening-capacity/releases/tag/v1.2.0). The [software concept DOI](https://doi.org/10.5281/zenodo.24000395) identifies the release series.

The `main` branch includes subsequent documentation and dependency-check maintenance recorded under **Unreleased** in [CHANGELOG.md](CHANGELOG.md). The `v1.2.0` tag and its published archives retain the released files. This maintenance preserves the scientific algorithms, survey inputs, reported results and artwork. Record the commit when using a later checkout.

Start with [REPRODUCIBILITY.md](REPRODUCIBILITY.md) for the complete dependency entry point and commands. The numerical conventions are documented in [NUMERICAL_CONTRACT_CONTEXT.json](NUMERICAL_CONTRACT_CONTEXT.json).

## Research materials and supplements

[Research materials and reproducibility supplements, version 1.0.0](https://doi.org/10.5281/zenodo.24620357), contain the aggregate-table collection and the screening-capacity, capacity-and-composition and country-context modules. The H8 and H9 modules are distributed in that collection separately from this software tree. The collection has its own version and DOI; its [concept DOI](https://doi.org/10.5281/zenodo.24620356) identifies the collection series.

## Reproduction

Create an environment with Python 3.12. The complete lock below covers the empirical engines, diagnostic tables, eight figures and the separate historical verifier. The tested operating system was Linux.

```sh
python3.12 -m venv ../screening-env
. ../screening-env/bin/activate
python -m pip install -r requirements-reproducibility.txt
python -m pip check
python -B reproduce.py --mode synthetic --output ../new_synthetic
python -B reproduce.py --mode diagnostics --output ../new_diagnostics
python -B reproduce.py --mode figures --output ../new_figures
python -B h7_capacity/reproduce.py --output ../new_historical_capacity
```

The synthetic suites include capacity inversion, exact score-block endpoints, six- and seven-policy menu regimes, independent verification and the original screening tests. Diagnostics regenerate seven reference CSVs covering menu intervals, country omissions and selection of the query band from the supplied aggregates. Figures mode produces eight PNG, PDF, SVG and ODG files per format. See the [gallery](figures/README.md) for the source of each output. Install LibreOffice Draw and Poppler for fresh native S5 exports. Add `--native-export` to figures or all mode to export each editable drawing to an additional PDF. All outputs must be written to new directories outside the software tree.

## Empirical reproduction

Obtain `WLD_2019-2023_FAT_v01_M_CSV.zip` under the terms of the [World Bank Microdata Library](https://microdata.worldbank.org/catalog/8209). Replace the input path below with the local file.

```sh
python -B reproduce.py --mode prepare --microdata /path/to/FAT.zip --output ../new_cohorts
python -B reproduce.py --mode acquisition --microdata /path/to/FAT.zip --output ../new_acquisition
python -B reproduce.py --mode diagnostics --h7-run ../new_acquisition/acquisition --output ../new_checked_diagnostics
python -B reproduce.py --mode all --microdata /path/to/FAT.zip --output ../new_full_run
```

The individual empirical modes are `pooled`, `transfer`, `conditional`, `followup` and `acquisition`. The combined command runs the empirical engines, tests, aggregate diagnostics and eight-figure build. Its diagnostics also verify the locally generated H7 outputs. The figures and aggregate-only diagnostics use the archived reporting tables. In H4, 19 of 7,800 country contrasts that were within 3.91 × 10⁻¹⁴ of zero became exactly zero after the numerical corrections, changing 18 sign-count cells in nine primary summary rows. Use the new empirical output for these counts. The frozen reporting tables retain their original values to support historical reconstruction. Empirical logs and detailed outputs belong in the private output directory.

To independently test the treatment of targets at case-free plateaus against two strict rational inverses, execute the optional analysis below. It fits the H7 models again using the authorised input. The result is an aggregate report that can be compared with `h7_capacity/diagnostics/inverse_on_empirical_targets.json`.

```sh
python -B acquisition/independent/check_empirical_inverse.py --repo . --microdata /path/to/FAT.zip --output ../new_inverse_check.json
```

The separate historical command `h7_capacity/reproduce.py` uses the repository's original reporting tables and an immutable pair of original software files in `h7_capacity/historical_support`. It verifies the historical aggregate derivative and its synthetic comparator. The current tests and empirical engines use the corrected numerical rules.

## Data and analytical comparisons

The source dataset is *Technology Sophistication Across Establishments 2019–2023*, release `WLD_2019-2023_FAT_v01_M`, DOI [10.48529/assd-3j65](https://doi.org/10.48529/assd-3j65). See the [survey and journal citations](RIGHTS_AND_PROVENANCE_EN.md#survey-attribution) for the producers, survey coverage and original download date. The required ZIP has SHA-256:

```text
6d77d3ffb9dcef2ca4534e1c438ddd2e0b357eb852e6c5b48aa5fa6c3cbe2f0e
```

The reader checks the input identity before empirical execution. The current raw-data routes do not require the four private historical X04/X06/X07/X10 exports.

The primary conditional comparison uses 13,996 establishments in 12 sources across 11 countries. A case has sales per worker at or below the source-specific weighted twentieth percentile, anchored before adoption matching. B contains sector, start year, multi-establishment status and foreign ownership. Country exclusion removes both India sources together. Training weights balance countries and the India sources, then sum to the training sample size. Numeric transformations are fitted on training data only. Score ties receive fractional contact probabilities that fill each source's expected weighted quota.

At the 50% source quota, adding most-used planning technology to the fixed logistic baseline increases equal-country mean yield from 23.44 to 25.21 cases per 100 expected weighted contacts. Holding each sector at its baseline contact mass retains an increment of 0.89. Country signs differ; these comparisons do not estimate intervention effects, monetary savings or prospective performance. The fixed shallow tree remains a sensitivity analysis. Selective querying retains its mean loss relative to full information.

The original pooled comparison uses 14,412 establishments and a single pooled quota. The matched planning–administration comparison uses 13,617 establishments. These populations and allocation contracts must be interpreted separately. The finance objective is reported unmet borrowing for production expansion over the previous three years.

## Components and licences

| Component | Purpose |
|---|---|
| `legacy/` | Pooled coarsening, deletion and coding transfer |
| `conditional/` and `followup/` | Conditional logistic screening, same-establishment function comparison and tree sensitivity |
| `acquisition/` | Sector-fixed allocation, selective measurement and capacity equivalents |
| `h7_capacity/` | Published historical aggregate verification and current scientific diagnostics |
| `reported_results/` and `figures/` | Supplied aggregate tables, editable drawings, previews and plotting scripts |
| `docs/` | Protocol provenance and historical validation |

The [component licence map](LICENSES.md) identifies the author-owned MIT code, CC BY 4.0 documentation/figures and third-party terms. The underlying survey data have separate access conditions. The root [citation metadata](CITATION.cff) identify the archived software release; the [file checksums](SHA256SUMS.txt) identify this checkout. From a clean extraction, run `python -B verify_files.py` to check every file and reject extra entries. The original [1.1.0 metadata](provenance/v1.1.0/PUBLISHED_BASELINE.json) describe the historical archive.

## Validation and release provenance

`RELEASE_VALIDATION.json`, `NUMERICAL_CONTRACT_CONTEXT.json` and `provenance/v1.1.0/` retain historical evidence from the underlying scientific validation and earlier publication. Their historical labels and dates identify those records. The preparation of the archived 1.2.0 release changed documentation and release metadata only; it did not rerun the empirical analysis or native figure export. `DISTRIBUTION_CHANGES.json` identifies that preparation, and [RELEASE_STATE.json](RELEASE_STATE.json) preserves its state on 27 November 2026. Those records describe packaging, while the published release is identified by DOI [10.5281/zenodo.24607471](https://doi.org/10.5281/zenodo.24607471). Subsequent maintenance of `main` is documented in the changelog.
