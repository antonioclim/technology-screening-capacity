# Data boundary

This software distribution supplies source code, public protocols, statistical aggregates and the source materials for three main and five supplementary figures. The associated [research materials and reproducibility supplements](https://doi.org/10.5281/zenodo.24620357) provide the aggregate-table collection and companion modules. The manuscript and submission documents are distributed separately.

## Included outputs

The pooled and transfer tables support the historical coding comparisons. H4/H5 tables report cross-country policy, contrast and function summaries. The eight CSVs in `figures/inputs/` supply the six original plots (Figures 1, 2 and S1–S4).

Three aggregate inputs in `h7_capacity/diagnostics/input/` support the capacity and query-policy analyses. The equal-country policy summaries supply Figure 3 and both policy menus. Country-level policy results supply the country-omission analysis and Figure S5. The selector projection contains cross-validation mean yields for five query bands, keyed by held-out group, model and quota. Seven diagnostic reference CSVs report penalty intervals, country-omission sequences and selector comparisons. The separate inverse-sensitivity JSON contains summary counts, differences and hashes; the optional check regenerates those summaries from an authorised local data file.

These are statistical reporting tables, not establishment records or individual contact lists. A field called `contact_probability` must be interpreted together with its aggregation keys; the name alone does not indicate row-level data.

## Excluded inputs and outputs

- Original FAT ZIP and raw data files
- Establishment identifiers, row-level derivatives and individual predictions
- Detailed private source/state/group results and fitted-model records
- Original X04/X06/X07/X10 exports and private parity references
- Private document audits and author-only submission material

## Re-execution

Obtain the exact [FAT release](https://doi.org/10.48529/assd-3j65) separately under its provider's conditions. The canonical raw-data workflows reconstruct the required inputs without the four private exports. Historical archived-input tools remain available for use with separately authorised inputs.

Empirical commands write detailed outputs outside the repository. Their generation does not authorise redistribution. Retain source attribution and assess disclosure and rights before sharing newly generated detailed tables. The dataset's own terms remain applicable; repository metadata does not relicense the underlying FAT data.
