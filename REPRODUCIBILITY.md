# Technology screening and capacity analysis software — reproducibility guide

This distribution is software version 1.2.0, accompanying *Technology Measurement and the Limits of Capacity Substitution in Firm Screening*. It derives from the verified complete distribution with SHA-256 `ce29e9470e4f1f743f9594fe729dee74956db7b0a6b91c58964f11f5737dd122`. Final preparation aligned documentation and release metadata; scientific code, inputs, numerical outputs, graphics and rights notices are unchanged. [RELEASE_STATE.json](RELEASE_STATE.json) records the archive as prepared for release on 27 November 2026. Publication details and any exact version DOI are supplied by the corresponding external release and archival record.

## Numerical and graphics provenance

The empirical engines, numerical modules, scientific inputs, reporting CSVs and mathematical verification code are unchanged from the complete 1.2.0 software used in the documented raw-data reproduction. Graphics changes remove embedded personal metadata from the 32 supplied images/drawings and generated outputs. The five graphics defaults, metadata helper, complete figure builder and figure dependency file are the previously verified versions. Cleaning preserves PNG image-data chunks and ODG drawing members, and checks PDF page geometry, text, links and rendered pixels.

The historical H7 wrapper uses an explicit metadata-only graphics overlay. It retains `h7_capacity/INTEGRATION_PROVENANCE.json` unchanged, preserves all numerical and CSV pins, and substitutes only the two graphics-script identities and the PNG identity affected by metadata removal. Its generated artwork is cleaned before final checks. Active integrity manifests identify this distribution. Historical release manifests retain their original scope. See `DISTRIBUTION_CHANGES.json`.

## Install the complete environment

Use Python 3.12 in a separate environment. The additional PyMuPDF dependency is required for metadata preservation; the historical 19-package lock alone is insufficient for the complete figure workflow.

```sh
python3.12 -m venv ../screening-env
. ../screening-env/bin/activate
python -m pip install -r requirements-reproducibility.txt
python -B verify_files.py
```

The complete lock retains the 19 historical scientific pins and adds `PyMuPDF==1.26.6`. Linux is the tested platform. LibreOffice Draw (`soffice`) and Poppler (`pdftoppm`) are additionally needed for optional native exports. Source data remain separately obtained under their provider's terms.

## Reproduce from the survey

Use a new output directory outside this extracted software folder. The required FAT ZIP has SHA256 `6d77d3ffb9dcef2ca4534e1c438ddd2e0b357eb852e6c5b48aa5fa6c3cbe2f0e`.

```sh
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 \
PYTHONDONTWRITEBYTECODE=1 python -B reproduce.py --mode all \
  --microdata /path/to/WLD_2019-2023_FAT_v01_M_CSV.zip \
  --output ../new_full_reproduction
```

This runs the corrected H4/H5/H7 engines, declared checks, diagnostics and figure generation. Its figures use archived reporting coordinates. The separately supplied H8 and H9 packages reproduce their own analyses; they are not part of this software tree.

## Figures and the historical aggregate derivative

```sh
python -B reproduce.py --mode figures --output ../new_figures
python -B h7_capacity/reproduce.py --output ../new_historical_capacity
```

Add `--native-export` to the first command to export all eight ODG drawings through LibreOffice. These commands do not fit empirical models. The historical command verifies aggregate capacity tables and graphical coordinates while preserving the historical numerical comparator. Outputs stay outside the source tree, so the integrity check remains valid.

The accompanying H7, H8 and H9 archives are manuscript supplements with their own instructions. H8 and H9 remain separate from this software tree. Historical validation and publication evidence retain their original scope. The root release record describes the archive at packaging. An exact version DOI may be associated with these unchanged bytes externally; it need not be inserted into the archive before release.
