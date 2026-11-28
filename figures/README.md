# Article figures

From the repository root, in the Python 3.12 environment described in [the reproducibility guide](../REPRODUCIBILITY.md), install the complete dependencies and run:

```sh
python -m pip install -r requirements-reproducibility.txt
python -B reproduce.py --mode figures --output ../new_figures
```

This entry point includes PyMuPDF, which the graphics metadata checks require.

The eight figures are written to `new_figures/figures/{png,pdf,svg,odg}`. The original six are regenerated with their plotting scripts and paired with the supplied editable Draw sources. Figure 3 and its Draw source are built from the archived policy summaries. Figure S5 and its Draw/SVG sources are built from recomputed country-omission intervals. With LibreOffice Draw and Poppler installed, the S5 PDF and PNG are exported afresh. On a machine without these optional applications, the command checks the regenerated SVG against the reference and verifies the supplied S5 PDF and PNG by SHA-256 before copying those two formats. Each format's origin is recorded in `FIGURE_REPLAY_QA.json`.

To generate an additional complete set of PDFs by opening all eight editable drawings with LibreOffice Draw, add `--native-export`. The separate `h7_capacity/reproduce.py` entry point reproduces the published H7 derivative against its pinned historical support. It remains useful for comparing original Figure 3 and Table 5 output hashes.

## Edit the artwork

Open a file from `native_odg/` in LibreOffice Draw. Text, paths, fills, strokes and point coordinates are editable objects. These drawings are not data-linked charts: editing a label does not update the underlying calculation, axis or series. Recalculate the results and update the corresponding artwork together when data or methods change.

The exact DejaVu Sans 2.35 regular and bold fonts used for the checked Draw exports are supplied in `fonts/`, with their licence notice. Install those fonts when matching the checked appearance. Preserve the font notice when redistributing them. The SHA256SUMS.txt file in this directory identifies the current eight-figure gallery, its inputs, fonts and scripts. The [historical manifest](../provenance/v1.1.0/figures/SHA256SUMS.txt) describes the seven-figure 1.1.0 gallery. The supplied vector PDFs provide a reference for visual comparison; the SVGs provide an alternative editable vector format.

## Numbering

Figures 1 and 2 cover the primary comparisons. Figure 3 gives the capacity diagnostic. Supplementary Figures S1–S4 cover the source and policy comparisons. Figure S5 displays country-omission sensitivity on the six-policy menu. See [source table](FIGURE_NUMBERING.tsv), [captions](CAPTIONS.md) and [alt text](ALT_TEXT.md).

## Figure 1

![Figure 1](preview_png/Figure_1.png)

Incremental planning yield from adding five-state MOST to B at a 50% quota within each source. The primary results exclude the scored country from estimation, averaging the two India sources within country. Secondary targets are scored after training on all twelve primary sources and are displayed separately. Horizontal segments run from zero to the fixed logistic yield contrast; no confidence intervals are shown.

[Editable ODG](native_odg/Figure_1.odg) · [Editable SVG](editable_svg/Figure_1.svg) · [Vector PDF](vector_pdf/Figure_1.pdf) · [Primary CSV](inputs/main/Figure_1_primary.csv) · [Secondary CSV](inputs/main/Figure_1_secondary.csv)

<details>
<summary>Detailed figure description</summary>

Dots show the change in cases per 100 expected weighted contacts when the baseline uses the most-used planning technology as an additional predictor. The contact quota is 50% in each source. Brazil gains 9.10 cases and Bangladesh gains 7.14. Croatia, Georgia, the Republic of Korea and Viet Nam lose cases. Squares below the primary countries mark the two secondary targets. Burkina Faso loses 8.94 and Cambodia gains 3.33. Each horizontal line connects a point to zero.

</details>

## Figure 2

![Figure 2](preview_png/Figure_2.png)

Consequences of replacing MOST with MAX at a 50% quota within each source. Panel A reports the yield of B plus MAX minus B plus MOST, in cases per 100 expected weighted contacts. Panel B reports total variation between their sectoral shares of expected contacts, in percentage points. Both procedures use the same firms, baseline and quota. India averages source-level results, including the source-level composition distances. The distances do not measure overlap between realised contact lists.

[Editable ODG](native_odg/Figure_2.odg) · [Editable SVG](editable_svg/Figure_2.svg) · [Vector PDF](vector_pdf/Figure_2.pdf) · [CSV](inputs/main/Figure_2_construct.csv)

<details>
<summary>Detailed figure description</summary>

At a 50% quota in each source, the left panel shows how yield changes when the most advanced adopted planning technology replaces the most-used technology. Across eleven countries, differences range from −11.55 cases per 100 expected weighted contacts in Brazil to +1.83 in Viet Nam. The right panel shows how far the two allocations differ in their sector shares of expected contacts. The equal-country mean distance is 6.83 percentage points in total variation. India contributes the average of its two source distances.

</details>

## Figure 3

![Figure 3](preview_png/Figure_3.png)

Query share and anchored baseline capacity at a 50% contact quota. Each point is one policy. Query share is the mean percentage of eligible survey-weighted mass consulted. Capacity is the mean anchored equivalent in percentage points. The two India sources are averaged before the eleven-country mean. Band labels denote nominal query fractions. The dashed segment joins the baseline and full querying for comparison. The tree selector’s gap of 0.010 percentage points below the segment is smaller than the plotted marker.

[Editable ODG](native_odg/Figure_3.odg) · [Editable SVG](editable_svg/Figure_3.svg) · [Vector PDF](vector_pdf/Figure_3.pdf) · [H7 aggregate input](../reported_results/H7/equal_country_policy_summaries.csv)

<details>
<summary>Detailed figure description</summary>

Each panel plots six policies at a 50% contact quota. The horizontal axis gives the share of eligible weighted mass queried and the vertical axis gives anchored baseline-equivalent contact capacity in percentage points. With logistic scores, the fixed 50% band sits above and to the left of the training-selected band. With tree scores, the selected policy falls 0.010 points below the dashed line joining the baseline and full querying. Each point gives the mean across eleven countries, averaging India’s two sources first.

</details>

## Figure S1

![Figure S1](preview_png/Figure_S1.png)

Yield and contact composition across survey sources
Panels A and B show the within-source 50% quota. Each primary source uses the coding chosen on the other sources. The two shaded secondary sources use the coding chosen on all primary sources. In panel C, the three ordered rules give 15.54 cases per 100 expected weighted contacts among the 162 eligible establishments in the original Burkina Faso cohort, against 20.71 for the lottery. At this quota all three cut-offs fall within the manual-planning block.

[Editable ODG](native_odg/Figure_S1.odg) · [Editable SVG](editable_svg/Figure_S1.svg) · [Vector PDF](vector_pdf/Figure_S1.pdf) · [CSV](inputs/transfer/within_source_quota_50_percent.csv)

<details>
<summary>Detailed figure description</summary>

At a 50% quota in each source, panels A and B compare digital coding and a three-group coding chosen on training sources with the full five planning states. Panel A gives yield differences and panel B gives distances between the shares of expected contacts across those states. Panel C reports absolute yields in the two shaded sources. In Burkina Faso’s 162-establishment sample the three ordered rules each find 15.54 cases per 100 expected weighted contacts and the lottery finds 20.71. In Cambodia’s 244-establishment sample the selected three-group rule finds 24.41.

</details>

## Figure S2

![Figure S2](preview_png/Figure_S2.png)

Expected yield at equal pooled weighted contact capacity
The upper panel reports cases per 100 expected weighted contacts. The lower panel reports additional cases per 100 eligible weighted establishments from retaining five states. The best binary is selected retrospectively at each quota. FAT denotes the Firm-level Adoption of Technology survey.

[Editable ODG](native_odg/Figure_S2.odg) · [Editable SVG](editable_svg/Figure_S2.svg) · [Vector PDF](vector_pdf/Figure_S2.pdf) · [CSV](inputs/pooled/capacity_curves.csv)

<details>
<summary>Detailed figure description</summary>

The upper panel plots cases per 100 expected weighted contacts as the pooled quota rises. At 50% coverage, ordering by all five planning states yields 24.59 and the digital boundary yields 24.19. The lower panel shows the gain from five states in cases per 100 eligible weighted establishments, using the digital boundary, integrated boundary or highest-yielding binary rule at each quota as the comparator.

</details>

## Figure S3

![Figure S3](preview_png/Figure_S3.png)

Original-state composition at 50% pooled expected weighted coverage
Shares describe expected weighted contacts by original planning-technology state under each ordered coding. They are not individual realised-list overlap. ERP denotes enterprise resource planning.

[Editable ODG](native_odg/Figure_S3.odg) · [Editable SVG](editable_svg/Figure_S3.svg) · [Vector PDF](vector_pdf/Figure_S3.pdf) · [CSV](inputs/pooled/list_composition.csv)

<details>
<summary>Detailed figure description</summary>

Four stacked bars and a table give the five planning-state shares of expected contacts at 50% pooled coverage. The five-state and digital rules both allocate 68.13% to manual methods. The digital rule reduces the standard-software share from 31.87% to 24.48%, distributing the difference across platform or mobile applications, specialised software and integrated ERP. The integrated-boundary rule and the lottery allocate 36.06% and 34.07% respectively to manual methods.

</details>

## Figure S4

![Figure S4](preview_png/Figure_S4.png)

Technology querying and sector allocation at the 50% quota
Panel (a) connects the prespecified nominal bands, not an estimated optimal frontier; stars show the nested-selected rules. Panel (b) uses the primary logistic model. Both India source results are averaged within country. The points are descriptive and have no confidence intervals.

[Editable ODG](native_odg/Figure_S4.odg) · [Editable SVG](editable_svg/Figure_S4.svg) · [Vector PDF](vector_pdf/Figure_S4.pdf) · [Country CSV](inputs/acquisition/country_sector_fixed.csv) · [Acquisition CSV](inputs/acquisition/mean_acquisition.csv)

<details>
<summary>Detailed figure description</summary>

At a 50% source quota, panel (a) plots mean yield gains against the weighted share queried. The training-selected band queries 84.63% with logistic scores and 63.78% with the tree. The gains are 1.07 and 1.22 cases per 100 expected weighted contacts respectively. Full querying gives gains of 1.77 and 1.89. Panel (b) pairs the full and sector-constrained logistic gains within each country. Reranking within the baseline sector budgets gains cases in eight countries and loses cases in three, for a mean gain of 0.89.

</details>

## Figure S5

![Figure S5](preview_png/Figure_S5.png)

Optimal acquisition policies as the penalty on querying rises.
At a 50% weighted contact quota, intervals show which of six policies maximises the anchored capacity equivalent less the penalty on the weighted query share under logistic scoring. The first row gives equal weight to all eleven reporting countries. Each subsequent row omits the named country from the mean while holding scores and allocations fixed. Adjacent policies tie at a boundary. B remains optimal beyond 16%.

[Editable ODG](native_odg/Figure_S5.odg) · [Editable SVG](editable_svg/Figure_S5.svg) · [Vector PDF](vector_pdf/Figure_S5.pdf) · [Country-level input](../h7_capacity/diagnostics/input/country_policy_results.csv)

<details>
<summary>Detailed figure description</summary>

At a 50% contact quota, the all-country row moves from Full to Band 50, Band 25, Band 10 and B. Omitting Brazil or Ghana removes Band 10 from the frontier. B takes over between 9.62% and 15.19% across omissions.

</details>

## Plotting source

`sources/plot_main_figures.py` produces Figures 1 and 2, `sources/plot_supplement_transfer.py` produces S1, `sources/plot_pooled.py` produces S2 and S3 and `sources/plot_acquisition.py` produces S4. `generate_all_figures.py` coordinates all eight figures. It calls the capacity builder for Figure 3 and the country-omission analysis plus Draw/SVG builder for S5. The separate `h7_capacity/reproduce.py` command supplies the historical checks for Figure 3. The directory `sources/historical/` preserves older diagnostic plots.
