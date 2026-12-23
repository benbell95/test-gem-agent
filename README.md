# England River Water Quality Analysis — NCEA RSN ARD (2021–2024)

Comprehensive statistical, spatial, temporal, chemical-screening, and ecological analysis of England’s river water quality using the **Defra / Environment Agency Natural Capital and Ecosystem Assessment (NCEA) River Surveillance Network (RSN) Analysis Ready Data (Open)**, paired with a fully self-contained interactive static HTML dashboard.

## Key Deliverables

- **Live Dashboard (GitHub Pages):** [https://benbell95.github.io/test-gem-agent/](https://benbell95.github.io/test-gem-agent/)
- **Interactive Static HTML Dashboard:** [`dashboard/index.html`](dashboard/index.html)
  - 100% self-contained single file (~801 KB, zero external CDN dependencies — opens cleanly via `file://` or any static web server).
  - 6 interactive tabs: *Overview & Benchmarks* (with censoring sensitivity toggle), *Spatial Map & Regions* (Natural Earth England coastline map with 1,382 clickable site markers + sortable Management Catchments), *Seasonality & Trends* (monthly regimes + paired `Panel_00` longitudinal check), *Metals & Emerging Chemicals* (BLM EQS, DOC moderation, LC-MS/GC-MS cocktail richness), *Archetypes & Ecology* (PCA biplot, Spearman FDR heatmap, CV Random Forest/Ridge drivers, land use & invasives), and *Synthesis, Implications & QA*.
- **Executive Summary & Policy Implications:** [`reports/executive_summary_and_implications.md`](reports/executive_summary_and_implications.md)
- **Technical Methodology, QA Audit & Results:** [`reports/technical_methodology_and_findings.md`](reports/technical_methodology_and_findings.md)
- **Processed Outputs & Summary Tables:** `data/processed/analysis_results.json` and `data/processed/tables/*.csv`

## Headline Findings (2021–2024)

- **40.6%** of sites exceed indicative alkalinity-stratified Orthophosphate thresholds; **35.8%** exceed 5.0 mg/L Nitrate-N; **28.2%** fail 2+ of 5 core benchmarks simultaneously.
- **Strong East–West divide:** Severn, Thames, and Anglian carry 8–17× higher median nutrient loads and far higher channel modification than Northumbria and Solway Tweed (Kruskal-Wallis `p < 0.001`).
- **Opposing seasonal drivers & 2022 drought signal:** Nitrate peaks in winter (3.62 mg/L) and DOC in autumn (5.30 mg/L), whereas Orthophosphate peaks in summer (0.064 mg/L overall; **0.100 mg/L** in `Panel_00` drought summer 2022 vs **0.060 mg/L** in wet summer 2024).
- **Ubiquitous chemical mixtures & herbicides:** 98.6% of 281 GC-MS screened sites had ≥1 detected organic compound (median **34**, max **152**); confirmed **Glyphosate > 0.1 µg/L at 52.9%** of sites (peak 83 µg/L) and **AMPA at 52.2%** (peak 28 µg/L).
- **Chemistry + habitat jointly drive ecology:** Combined 5-fold CV Random Forest predicts macroinvertebrate `WHPT ASPT` at **R² = 0.806** (vs 0.746 chemistry-only, 0.613 habitat-only).

## Reproducing the Pipeline

```bash
python3 -m pip install pandas numpy scipy scikit-learn statsmodels
python3 src/01_download_data.py
python3 src/02_qa_and_prepare.py
python3 src/03_comprehensive_analysis.py
python3 src/04_build_dashboard.py
```

Raw downloads (`data/raw/`) are gitignored; running `src/01_download_data.py` fetches the official files directly from Defra’s Data Services Platform.

## Data Source & Licence

- **Dataset:** [River Surveillance Network Analysis Ready Data (NCEA)](https://environment.data.gov.uk/dataset/21763290-f395-4ca1-bcf6-884c2e7548d4) (`21763290-f395-4ca1-bcf6-884c2e7548d4`)
- **Attribution:** © Environment Agency copyright and/or database right 2025. All rights reserved.
- **Licence:** Open Government Licence v3.0
- **Coastline polygons:** Natural Earth (`ne_50m_admin_0_map_subunits`, public domain)
