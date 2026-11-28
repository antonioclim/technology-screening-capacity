# Licences and provenance

## Component licences

Antonio Clim's original source code, tests and operational software configuration are licensed under the [MIT License](LICENSE). His original documentation, public protocol documentation and original figures are licensed under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). The [component licence map](LICENSES.md) defines these scopes and the boundaries for supplied aggregate tables.

Inherited notices are retained unchanged in [legacy_licences](legacy/transfer/extractor/vendor/provenance/legacy_licences/). Their historical titles and paths describe the material they originally accompanied. They do not replace the current repository map. Preserve applicable component notices and third-party exceptions when reusing or redistributing material. Dependencies remain subject to their respective upstream licences.

## Data source

The World Bank FAT dataset is acquired separately and is not relicensed. Its citation and access conditions remain applicable. The repository contains reported statistical aggregates and plotting inputs; it does not distribute raw FAT records or the original private exports. Existing content grants and applicable source conditions remain in force for supplied aggregate tables. See [DATA_BOUNDARY_EN.md](DATA_BOUNDARY_EN.md).

The [World Bank Microdata Library terms](https://microdata.worldbank.org/index.php/terms-of-use) provide for statistical and scientific research and reporting aggregated information. This does not grant permission to redistribute the supplied microdata, identify establishments or treat the underlying data as author-owned material.

## Survey attribution

Cirera, X., Comin, D., & Cruz, M. (2026). *Technology Sophistication Across Establishments, 2019–2023* (WLD_2019-2023_FAT_v01_M) [Data set]. World Bank Microdata Library. https://doi.org/10.48529/assd-3j65

The Firm-level Adoption of Technology (FAT) Survey covers Bangladesh, Brazil, Burkina Faso, Cambodia, Chile, Croatia, Ethiopia, Georgia, Ghana, India, Kenya, Poland, Senegal, South Korea and Vietnam. The study records 15 August 2026 as the original download date from the World Bank Microdata Library. The analytical cohorts used here are documented in the README. [Survey catalogue](https://microdata.worldbank.org/catalog/8209).

Cirera, X., Comin, D., & Cruz, M. (2026). Technology sophistication across establishments. *The Quarterly Journal of Economics, 141*(3), 2025–2085. https://doi.org/10.1093/qje/qjag018

## Repository provenance

The archived 1.2.0 release adds the current numerical rules, regressions, aggregate diagnostics and Figure S5. The root `SHA256SUMS.txt` identifies the files in this checkout; subsequent maintenance of the main branch is recorded in `CHANGELOG.md`. All eight ODG drawings contain individually editable paths and text. The drawings have no live link to the statistical data. The DejaVu Sans fonts retain their licence notice. The tested figure builds and native exports used Linux.

The published 1.1.0 baseline introduced the H7 capacity derivative, seven native editable drawings and their vector PDF references. The [historical metadata directory](provenance/v1.1.0/PUBLISHED_BASELINE.json) preserves its original inventory, citation, validation and pre-publication state. The root citation identifies archived software version 1.2.0. Its release and development records retain their original packaging scope. The historical H7 and drawing sources are identified in `h7_capacity/INTEGRATION_PROVENANCE.json` and `figures/NATIVE_FIGURE_PROVENANCE.json`. The archived public v1.0.0 baseline derives from the R1 repository and H9 scientific software and has immutable commit `1ce158cb5c076de75257343ca5899c558849c518`. The protocol projections and historical locks retain their original scope. See [protocol provenance](docs/PROTOCOL_PROJECTIONS.md).

Version 1.2.0, published on 28 November 2026, has DOI [10.5281/zenodo.24607471](https://doi.org/10.5281/zenodo.24607471). Version 1.1.0, published on 13 November 2026, has DOI [10.5281/zenodo.24186153](https://doi.org/10.5281/zenodo.24186153). The version 1.0.0 DOI is [10.5281/zenodo.24000396](https://doi.org/10.5281/zenodo.24000396). The immutable 1.2.0 packaging record correctly retains the absence of an assigned version DOI on 27 November 2026.

The associated [research materials and reproducibility supplements, version 1.0.0](https://doi.org/10.5281/zenodo.24620357), were published separately on 28 November 2026. Their component notices and source-data conditions govern reuse of that collection.
