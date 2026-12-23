# Technical Methodology, QA Audit & Detailed Quantitative Findings

**Project:** Comprehensive Analysis of England River Water Quality — NCEA River Surveillance Network (RSN) ARD (Open)  
**Source Dataset:** [Defra Data Services Platform — River Surveillance Network Analysis Ready Data (NCEA)](https://environment.data.gov.uk/dataset/21763290-f395-4ca1-bcf6-884c2e7548d4) (`21763290-f395-4ca1-bcf6-884c2e7548d4`)  
**Period:** 1 January 2021 – 31 December 2024 (first 4 years of a 5-year rotating panel cycle)  
**Licence:** Open Government Licence v3.0 (`© Environment Agency copyright and/or database right 2025. All rights reserved.`)

---

## 1. Reproducible Pipeline Architecture

The entire workflow runs deterministically from four scripts in `src/`:

1. [`src/01_download_data.py`](../src/01_download_data.py) — Downloads `NCEA_River_Surveillance_Network_ARD_Open.zip` (~12.06 MB) and the Data Dictionary ODS directly from `environment.data.gov.uk/api/datasets/68444e44-461e-45f8-a7f8-d5296eaf2da9/files/.../download` (`GET` routes; `api.agrimetrics.co.uk` is not used). Extracts 17 CSVs and parses ODS `Readme`, `TOC`, and `ChangeLog` sheets into `data/processed/data_dictionary_notes.json`.
2. [`src/02_qa_and_prepare.py`](../src/02_qa_and_prepare.py) — Builds relational site-master table, executes outlier & censoring audits, separates biological vs environment-only macroinvertebrate records, filters `review_flag == 'Yes'`, joins LC-MS/GC-MS detections to the Target Database, and outputs `data/processed/qa_audit.json`.
3. [`src/03_comprehensive_analysis.py`](../src/03_comprehensive_analysis.py) — Executes seven statistical & spatial modules, exporting `data/processed/analysis_results.json` (strictly sanitised with `allow_nan=False`) and CSV tables in `data/processed/tables/`.
4. [`src/04_build_dashboard.py`](../src/04_build_dashboard.py) — Bundles `analysis_results.json` and simplified Natural Earth England/Wales/Scotland coastline polygons (`data/processed/uk_coastline.json`, 4,812 bytes) into a single zero-CDN static HTML dashboard (`dashboard/index.html`).

---

## 2. Data Quality Assurance & Caveats Compliance

### 2.1 Network Structure & Sample Point Deduplication
- **Sites master:** 1,600 sites (1,573 Active, 27 Retired) across 11 panels (`Panel_00`–`Panel_05`: 100 sites each; `Panel_06`–`Panel_10`: 200 sites each) and 10 River Basin Districts (RBDs).
- **Sample point duplicates:** `RSN Water Quality Sample Points.csv` contains 1,601 rows for 1,600 sites because `RSN1803` has both a `Superseded` and `Current` row (`RSN1803B`). `RSN Ecology Sample Points.csv` contains 1,601 rows with superseded+current duplicates for `RSN0790` and `RSN1803`. Only `Current` records were retained.
- **Monitoring coverage (2021–2024):**
  - Water quality chemistry (WIMS): **1,384 sites**, **21,689 unique samples**, **186 determinands**
  - Macroinvertebrate biological surveys (`whpt_aspt` non-null): **1,306 valid sites** (3,383 valid rows)
  - Macrophyte surveys (`rmni` non-null): **1,210 valid sites** (1,647 valid rows)
  - Diatom surveys: **1,122 valid sites** (2,850 valid rows)
  - River Habitat Surveys (RHS, `ACCEPTED`): **1,057 unique sites** (540 complete 10-spot-check, 517 mostly complete 7–9 spot-check)
  - Organic screening denominators: **281 GC-MS screened sites** (`det 4994`, 3,918 samples); **13 LC-MS screened sites** (`det 7299`, 163 samples); **289 unique sites** with ≥ 1 detection row in `RSN LCMS GCMS Samples.csv`.

### 2.2 Water Quality Outlier & Purpose Audit
- **Raw rows:** 738,918 (`2021`: 172,089; `2022`: 184,726; `2023`: 177,877; `2024`: 204,186). All rows are `sample_material_code == '2AZZ'` (River / Running Surface Water).
- **Purpose codes:** `MN` (national agency policy monitoring) = 737,765 (99.84%); `PN` = 1,153 (0.16%).
- **Outliers excluded:** **40** physically impossible numeric values (0.005% of dataset):
  - `0061` pH outside `[2, 12]`: **1**
  - `9901` Dissolved Oxygen (%) outside `[0, 250]`: **2**
  - Negative non-temperature chemical concentrations: **37**
  - Cleaned numeric rows retained: **738,878**.

### 2.3 Left-Censored (`< LOD`) Handling & Method Shifts
Across all numeric water-quality records, **292,225 (39.55%)** are left-censored (`meas_sign == '<'`), **446,479** are exact measurements, and **214** are right-censored (`>`).

**Never dropping `<` values**, we construct three substitution columns for explicit sensitivity analysis:
- `val_low`: `0.0` for `<` values (lower bound / confirmed detections only).
- `val_mid`: `0.5 × LOD` for `<` values (standard primary estimate).
- `val_high`: `1.0 × LOD` for `<` values (upper bound).

**Inter-annual LOD shift audit** (Data Dictionary Caveat #2): Flagged determinands where `max(median_LOD_year) / min(median_LOD_year) ≥ 1.5` across 2021–2024:
- Across all 186 determinands, **11** exhibited ≥ 1.5× median LOD shifts. Among our 32 target determinands, 4 triggered this flag:
  - `6037` Aluminium, Dissolved (37.1% `<`, ratio **2.0×**)
  - `0180` Orthophosphate, reactive as P (5.0% `<`, ratio **10.0×**)
  - `6450` Copper, Dissolved (0.3% `<`, ratio **10.0×**)
  - `9686` Nitrogen, Total as N (0.03% `<`, ratio **10.0×**)

**Glyphosate & AMPA elevated-LOD nuance:** Although most censored samples carry `LOD = 0.1 µg/L` (Glyphosate: 2,145; AMPA: 1,753), matrix interference produced raised LODs up to `8.0 µg/L` (Glyphosate) and `7.0 µg/L` (AMPA). Consequently, `mid`/`high` substitution inflates apparent exceedance above `0.1 µg/L` (AMPA: 52.2% confirmed detected >0.1 µg/L vs 58.0% mid / 59.8% high). Both reports and the dashboard explicitly quote **lower-bound confirmed detections** (52.9% Glyphosate, 52.2% AMPA) alongside sensitivity bounds.

### 2.4 Ecology Review Flags & Non-WFD Caveat
- Macroinvertebrates: **1,421** environment-only rows separated from biological surveys (`whpt_aspt` non-null); **31** rows with `review_flag == 'Yes'` excluded.
- Macrophytes: **42** rows with `review_flag == 'Yes'` excluded.
- Diatoms: **5** rows with `review_flag == 'Yes'` excluded.
- **No statutory WFD classifications (Caveat #8):** RSN sites were selected for unbiased national representation rather than compatibility with RICT, LEAFPACS2, or DARLEQ3 model domains. All benchmarks herein are **indicative screening thresholds** only.

### 2.5 LC-MS / GC-MS Target Database Join
- `RSN LCMS GCMS Samples.csv` (44,288 detection rows; `GCMS`: 37,632; `LCMS`: 6,656; `less_than_flag == 'No'` for 44,287 rows) joined to `RSN LCMS GCMS Target Database.csv` (1,934 target compounds) on `(method_number_name, cas_number)`.
- **Match rate:** **91.7%** (40,611 / 44,288 rows). All 3,677 unmatched rows are GC-MS **non-target / tentatively identified library matches** (most notably organophosphate flame retardants such as `1-chloro 2-propanol phosphate(3:1)` [1,079 hits] and `Bis(1-chloro-2-propyl) (3-chloro-1-propyl) phosphate` [672 hits], synthetic musk Galaxolide, and `2-(Methylmercapto)benzothiazole`).
- **True screened denominators** from `RSN Water Quality Samples.csv`:
  - `det 4994` (GC-MS): **3,918 samples** across **281 sites** (2,371 target detected; 1,398 target + other; 93 no target detected; 56 no target but other detected).
  - `det 7299` (LC-MS): **163 samples** across **13 sites** (all 163 reported target compounds detected).

---

## 3. Summary of Statistical Methods

All spatial/national comparisons aggregate **to site-level medians/means first** so that annually sampled `Panel_00` sites do not overweight national distributions.

1. **National Baseline & Bootstrap CIs:** Site-level P10, P25, Median, P75, P90, plus **1,000-iteration bootstrap 95% confidence intervals** around the site median.
2. **Indicative Benchmarks & Multi-Stressor Index:**
   - Orthophosphate (`0180`): site mean > `0.05` (upland), > `0.10` (lowland), and alkalinity-stratified (`<50 mg/L CaCO₃`: 0.05; `50–200`: 0.07; `>200`: 0.10 mg/L).
   - Ammoniacal N (`0111`): site P90 > `0.30` (upland / `<50 mg/L` alk) or > `0.60 mg/L` (`≥50 mg/L` alk).
   - Nitrate (`0117`): site mean > `5.0 mg/L N` (eutrophic enrichment) and > `11.3 mg/L N` (50 mg/L NO₃).
   - Dissolved Oxygen (`9901`): site P10 < `60%` and < `70%`.
   - pH (`0061`): site P5 < `6.0` or P95 > `9.0`.
   - BLM Bioavailable Metals vs UK WFD Annual Average EQS: Cu > `1.0`, Zn > `10.9`, Ni > `4.0`, Pb > `1.2`, Mn > `123.0 µg/L`.
   - Multi-stressor index: sum of failures across the 5 core criteria (PO₄ alk-strat., NO₃ > 5, NH₄ P90 alk-strat., DO P10 < 60%, pH 6–9) for the 1,381 sites with complete data.
3. **Regional Hypothesis Testing:** Kruskal-Wallis $H$-test and epsilon-squared ($\epsilon^2 = (H - k + 1)/(N - k)$) across the **9 major RBDs**, explicitly excluding **Dee ($n = 3$)** per Caveat #7. Geographic gradients measured via Spearman $\rho$ against WGS84 longitude and latitude.
4. **Longitudinal Control (`Panel_00`):** Restricted to `Panel_00` sentinel sites present in **all four years** (`n = 92`). Evaluated using the non-parametric paired **Friedman test** ($\chi^2$, $p$) and site-level 2021–2024 **Theil-Sen slopes**.
5. **Multivariate Typology (PCA & K-Means):** 1,327 sites with complete 10-variable chemistry (`log1p` on positive skewed concentrations, `StandardScaler`). Evaluated `k ∈ {3, 4, 5, 6}` via Silhouette score; selected `k = 4` (`sil = 0.1909`, `PC1–PC3` = 70.27% variance) for hydrochemical interpretability.
6. **Integrated Ecosystem Modelling:** Spearman correlation matrix (13 chemistry/habitat variables × 8 ecological metrics) with **Benjamini-Hochberg FDR** (`q_fdr`). Variance decomposition using 5-fold cross-validated **Random Forest Regressor** (200 trees, `max_depth=12`) and **Ridge Regression** ($\alpha=10$) comparing *Chemistry only*, *Habitat & Silt only*, and *Combined*, plus holdout permutation feature importances (15 repeats).

---

## 4. Key Quantitative Tables

### 4.1 Indicative Screening Benchmark Exceedances (Site-Level)

| Benchmark | n Sites | Lower (0) | Mid (0.5×LOD) | Upper (LOD) |
|---|---:|---:|---:|---:|
| Orthophosphate > 0.05 mg/L P | 1,382 | 54.0% | 54.0% | 54.2% |
| Orthophosphate > Alk-Stratified | 1,382 | 40.6% | 40.6% | 40.6% |
| Orthophosphate > 0.10 mg/L P | 1,382 | 35.1% | 35.1% | 35.1% |
| Nitrate > 5.0 mg/L N | 1,382 | 35.8% | 35.8% | 35.8% |
| Nitrate > 11.3 mg/L N (50 mg/L NO₃) | 1,382 | 4.6% | 4.6% | 4.6% |
| Ammoniacal N P90 > 0.30 mg/L N | 1,382 | 12.0% | 12.0% | 12.0% |
| Ammoniacal N P90 > Alk-Stratified | 1,382 | 6.0% | 6.0% | 6.0% |
| Dissolved Oxygen P10 < 70% sat | 1,382 | 15.6% | 15.6% | 15.6% |
| Dissolved Oxygen P10 < 60% sat | 1,382 | 9.2% | 9.2% | 9.2% |
| pH outside 6.0–9.0 (P5/P95) | 1,381 | 4.6% | 4.6% | 4.6% |
| Glyphosate > 0.1 µg/L (any sample) | 272 | 52.9% | 53.7% | 55.1% |
| AMPA > 0.1 µg/L (any sample) | 276 | 52.2% | 58.0% | 59.8% |
| Zinc (BLM) > 10.9 µg/L | 283 | 3.9% | 3.9% | 3.9% |
| Manganese (BLM) > 123.0 µg/L | 283 | 1.8% | 1.8% | 1.8% |
| Lead (BLM) > 1.2 µg/L | 281 | 1.1% | 1.1% | 1.1% |
| Copper (BLM) > 1.0 µg/L | 281 | 0.7% | 0.7% | 0.7% |
| Nickel (BLM) > 4.0 µg/L | 283 | 0.3% | 0.3% | 0.3% |

### 4.2 River Basin District (RBD) Regional Summary

| RBD | WQ Sites | PO₄ Med (mg/L) | PO₄ Fail | NO₃ Med (mg/L) | NO₃ > 5 | WHPT ASPT | HMS Med | Balsam % |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Dee *(`n < 10`)* | 3 | 0.130 | 66.7% | 8.78 | 66.7% | 4.62 | 110 | 50.0% |
| Severn | 152 | 0.100 | 65.8% | 4.27 | 42.1% | 5.57 | 873 | 31.4% |
| Thames | 151 | 0.100 | 56.3% | 5.71 | 62.3% | 5.07 | 2,660 | 33.6% |
| Anglian | 162 | 0.081 | 53.7% | 7.31 | 75.3% | 4.46 | 2,832 | 17.8% |
| Humber | 276 | 0.046 | 39.5% | 3.75 | 40.9% | 5.29 | 1,990 | 40.6% |
| South East | 79 | 0.041 | 34.2% | 2.08 | 22.8% | 5.07 | 785 | 22.6% |
| South West | 261 | 0.032 | 32.2% | 2.50 | 21.1% | 6.54 | 545 | 29.1% |
| North West | 151 | 0.024 | 35.1% | 0.78 | 13.9% | 6.32 | 484 | 52.9% |
| Solway Tweed | 54 | 0.011 | 13.0% | 0.36 | 1.9% | 6.69 | 190 | 33.3% |
| Northumbria | 93 | 0.010 | 7.5% | 0.43 | 4.3% | 6.45 | 370 | 20.0% |

*Kruskal-Wallis effect sizes (9 major RBDs, excl. Dee; all `p < 0.001`):* Conductivity $\epsilon^2 = 0.383$, RMNI $\epsilon^2 = 0.311$, Nitrate $\epsilon^2 = 0.280$, Alkalinity $\epsilon^2 = 0.277$, WHPT ASPT $\epsilon^2 = 0.259$, HMS $\epsilon^2 = 0.171$, DO % $\epsilon^2 = 0.167$, Orthophosphate $\epsilon^2 = 0.166$, DOC $\epsilon^2 = 0.134$, Ammoniacal N $\epsilon^2 = 0.108$.

### 4.3 `Panel_00` Paired Longitudinal Analysis (`n = 92` sites, 2021–2024)

| Determinand | 2021 | 2022 | 2023 | 2024 | JJA 2022 vs 2024 | Friedman χ² | p-value | % Inc. |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Orthophosphate (mg/L P) | 0.066 | 0.064 | 0.057 | 0.057 | 0.100 vs 0.060 | 15.81 | 0.0012 | 33.7% |
| Nitrate (mg/L N) | 3.30 | 3.56 | 3.64 | 3.35 | 2.46 vs 2.99 | 5.28 | 0.152 | 37.0% |
| Ammoniacal N (mg/L N) | 0.023 | 0.017 | 0.018 | 0.030 | 0.023 vs 0.015 | 5.10 | 0.165 | 45.7% |
| DOC (mg/L C) | 4.30 | 4.13 | 4.23 | 4.68 | 4.05 vs 3.85 | 8.80 | 0.032 | 56.5% |
| Dissolved O₂ (% sat) | 94.8 | 95.6 | 96.0 | 96.2 | 93.5 vs 95.8 | 7.23 | 0.065 | 54.3% |
| Water Temp (°C) | 10.3 | 11.2 | 11.4 | 10.9 | 15.8 vs 14.9 | 23.98 | <0.001 | 59.8% |
| Conductivity (µS/cm) | 574 | 583 | 559 | 556 | 575 vs 555 | 64.72 | <0.001 | 19.6% |

### 4.4 Ecological Predictive Modelling (5-Fold Cross-Validation)

| Target | n Sites | Feature Block | RF R² (SD) | RF MAE | Ridge R² |
|---|---:|---|---:|---:|---:|
| **WHPT ASPT** (Macroinvertebrates) | 959 | Chemistry only | 0.746 (0.047) | 0.460 | 0.701 |
| **WHPT ASPT** (Macroinvertebrates) | 959 | Habitat & Silt only | 0.613 (0.049) | 0.573 | 0.611 |
| **WHPT ASPT** (Macroinvertebrates) | 959 | **Combined (Chem + Hab)** | **0.806 (0.025)** | **0.404** | **0.778** |
| **RMNI** (Macrophytes) | 921 | Chemistry only | 0.689 (0.038) | 0.555 | 0.674 |
| **RMNI** (Macrophytes) | 921 | Habitat & Silt only | 0.469 (0.042) | 0.710 | 0.495 |
| **RMNI** (Macrophytes) | 921 | **Combined (Chem + Hab)** | **0.728 (0.030)** | **0.515** | **0.720** |

Top permutation importances (Combined RF):
- **WHPT ASPT:** Conductivity (0.215), DO % (0.111), HQA Habitat Quality (0.058), Ammoniacal N (0.055), Bed Silt % (0.040), DOC (0.025).
- **RMNI:** Conductivity (0.299), HQA Habitat Quality (0.095), Alkalinity (0.049), DOC (0.016), Orthophosphate (0.013), DO % (0.009).

---

## 5. Additional Exported CSV Tables

All detailed machine-readable tables are saved under `data/processed/tables/`:
- `wq_censoring_audit.csv` — Per-determinand `< LOD` rates & annual median LOD shifts (all 186 determinands)
- `national_determinand_summary.csv` — 32 target determinands with bootstrap 95% CIs & censoring sensitivity means
- `rbd_summary.csv` — Full metrics across 10 River Basin Districts
- `mancat_summary.csv` — Management Catchment rankings (`n ≥ 5` WQ sites)
- `panel00_longitudinal.csv` — Paired annual `Panel_00` medians, Friedman tests & Theil-Sen slopes
- `lcms_gcms_top_compounds.csv` — Full detected organic compound table with site/sample frequencies
- `sites_integrated_analysis.csv` — Site-level master table joining chemistry, ecology, habitat, cocktail richness & archetype
