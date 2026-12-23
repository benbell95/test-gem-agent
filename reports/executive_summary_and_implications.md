# Executive Summary & Policy Implications: England River Water Quality (NCEA RSN, 2021–2024)

> **Experimental Baseline Note:** This analysis uses the Environment Agency / Defra *Natural Capital and Ecosystem Assessment (NCEA) River Surveillance Network (RSN) Analysis Ready Data (Open)* covering **1 January 2021 to 31 December 2024**. Because the RSN operates on a 5-year rotating panel cycle (completing its first full national baseline in 2029), this release represents a partial subset (1,384 of 1,600 sites with water chemistry). Benchmarks reported below are **indicative screening thresholds**, *not* statutory Water Framework Directive (WFD) waterbody classifications.

---

## 1. Why the River Surveillance Network Matters

Historically, routine river water quality monitoring in England has often prioritised known problem reaches, regulated sewage discharges, or specific investigative pressures. While vital for enforcement, targeted sampling can bias national averages.

The **River Surveillance Network (RSN)** solves this by applying a **Generalised Random Tessellation Stratified (GRTS)** rotating panel design across **1,600 English river sites**:
- Every panel (`Panel_00` through `Panel_10`) is spatially balanced and representative of English watercourses inside the sampling frame.
- `Panel_00` (100 sentinel sites) is sampled **every year**, while rotating panels provide wide national spatial coverage across the 5-year cycle.
- Water chemistry (WIMS), ecological surveys (Biosys: macroinvertebrates, macrophytes, diatoms), organic contaminant screening (LC-MS/GC-MS), and physical habitat surveys (Ecosys RHS) are integrated at the same sites.

This analysis synthesises **738,878 quality-checked chemical measurements** (21,689 water samples across 1,384 sites), **44,288 organic screening detections**, **3,383 valid macroinvertebrate biological surveys**, **1,647 macrophyte surveys**, **2,850 diatom surveys**, and **1,057 River Habitat Surveys**.

---

## 2. Headline State of England’s Rivers (2021–2024)

| Indicator | Result | Context / Interpretation |
|---|---:|---|
| **Orthophosphate (> Alk-stratified indicative limit)** | **40.6%** of sites | 54.0% exceed 0.05 mg/L P; 35.1% exceed 0.10 mg/L P (n = 1,382 sites) |
| **Nitrate (> 5.0 mg/L N eutrophication threshold)** | **35.8%** of sites | 4.6% exceed 11.3 mg/L N (50 mg/L NO₃ NVZ / drinking water limit) |
| **Ammoniacal N (P90 > Alk-stratified limit)** | **6.0%** of sites | 12.0% exceed P90 > 0.30 mg/L N |
| **Dissolved Oxygen (P10 < 60% / < 70%)** | **9.2% / 15.6%** of sites | Acute low-oxygen stress disproportionately affects slow lowland rivers |
| **Multi-stressor co-exceedance (≥ 2 of 5 core limits)** | **28.2%** of sites | Only **38.7%** pass all 5 core physicochemical screening benchmarks |
| **Glyphosate & AMPA (> 0.1 µg/L confirmed)** | **52.9% / 52.2%** of sites | Peak detected: **83.0 µg/L** Glyphosate; **28.0 µg/L** AMPA |
| **GC-MS chemical cocktail richness** | **34** cmpds (median) | 98.6% of 281 screened sites had ≥1 compound; max **152** compounds |
| **BLM bioavailable metals (AA EQS exceedance)** | **0.3% – 3.9%** of sites | Highest: Zinc (3.9%), Manganese (1.8%), Lead (1.1%), Copper (0.7%) |
| **Himalayan balsam (riparian invasive plant)** | **33.3%** of RHS reaches | 352 of 1,057 surveyed reaches (peaks at **52.9%** in North West) |

---

## 3. Five Key Analytical Findings

### 1. Nutrient Enrichment and Multi-Stressor Pressures Are Widespread
Nutrient pollution is by far the most pervasive chemical pressure across England. More than **two in five sites (40.6%)** exceed alkalinity-stratified indicative Orthophosphate limits, and **more than one in three (35.8%)** exceed 5.0 mg/L Nitrate-N. Crucially, pressures stack together: **21.3% of English rivers (294 of 1,381 sites)** fail *both* Orthophosphate and Nitrate benchmarks simultaneously, while **28.2%** fail two or more core chemical benchmarks.

### 2. A Stark East–West, Lowland–Upland Divide
Kruskal-Wallis tests confirm highly significant regional disparities across the 9 major River Basin Districts (excluding Dee, n = 3; all `p < 0.001`):
- **Highest pressure (South, East & Central):** **Severn** (median PO₄ = 0.100 mg/L, 65.8% exceedance), **Thames** (PO₄ = 0.100 mg/L, 56.3%; NO₃ = 5.71 mg/L), and **Anglian** (PO₄ = 0.081 mg/L, 53.7%; NO₃ = 7.31 mg/L, 75.3% > 5 mg/L N) exhibit both heavy nutrient enrichment and severely modified channels (median Habitat Modification Score [HMS] 873–2,832).
- **Lowest pressure (North & Far South West):** **Northumbria** (PO₄ = 0.010 mg/L, 7.5% exceedance; WHPT ASPT = 6.45) and **Solway Tweed** (PO₄ = 0.011 mg/L, 13.0%; WHPT ASPT = 6.69) have 8–17× lower nutrient concentrations and largely natural river channels (HMS 190–370).
- **Local hotspots:** Among Management Catchments with ≥ 5 sites, the highest median Orthophosphate occurs in **Mole** (0.260 mg/L), **London** (0.240 mg/L, HMS 3,715), **Colne** (0.235 mg/L), **Wey and Trib** (0.195 mg/L), and **Essex Combined** (0.195 mg/L). Conversely, **South West Lakes** (0.0015 mg/L), **New Forest** (0.0042 mg/L), **Wear** (0.0058 mg/L), **Tyne** (0.0070 mg/L), and **Lune** (0.0074 mg/L) stand out as near-reference systems.

### 3. Two Distinct Seasonal Pathways — Plus a Clear 2022 Drought Signal
Hydrochemistry reveals two opposing pollution engines operating across the year:
- **Diffuse winter/autumn runoff:** **Nitrate** peaks in **Winter (DJF, 3.62 mg/L)** and falls to 2.53 mg/L in summer as arable land drains during wet months and aquatic plants take up nitrogen. **DOC** peaks in **Autumn (SON, 5.30 mg/L)** when soils re-wet and flush organic carbon into rivers.
- **Low-flow point-source dilution failure:** **Orthophosphate** moves in the *opposite* direction — peaking in **Summer (JJA, 0.064 mg/L)** and **Autumn (0.059 mg/L)** compared with **Spring (0.033 mg/L)**.
- **Controlled `Panel_00` longitudinal check (n = 92 sentinel sites sampled in all 4 years):** Annual medians varied significantly for Orthophosphate (Friedman χ² = 15.81, `p = 0.001`), Water Temperature (χ² = 23.98, `p < 0.001`), and Conductivity (χ² = 64.72, `p < 0.001`). In summer (JJA), `Panel_00` median Orthophosphate jumped to **0.100 mg/L P** during the **2022 drought/heatwave** — **67% higher** than in wet summer 2024 (**0.060 mg/L P**). With only 4 years of data, these shifts represent *climate-driven inter-annual variability*, not yet long-term structural trends.

### 4. Ubiquitous Organic Chemical Cocktails and Moderated Metal Toxicity
- **Semi-quantitative organic screening (GC-MS, 281 screened sites; LC-MS, 13 screened sites):** Across 44,288 detections (91.7% matched to the Target Database), pesticides/herbicides accounted for **21.4%** of detections, PAHs **18.9%**, industrial/solvents **15.8%**, pharmaceuticals/veterinary drugs **13.9%**, sewage/lifestyle markers **10.5%**, and flame retardants/plasticisers **10.2%**.
- The most frequently detected compounds across GC-MS screened sites are **Fluoranthene (94.3%)**, **Pyrene (94.3%)**, **Caffeine (90.7%)**, **DEET (84.0%)**, **Chrysene (79.7%)**, **Benz[a]anthracene (79.4%)**, and **Diphenyl sulfone (78.6%)**. Non-target/library hits also flagged widespread organophosphate flame retardants such as **TCPP** (`1-chloro 2-propanol phosphate(3:1)`, 54.4% of sites).
- **Chemical cocktails track sewage and ecological stress:** GC-MS site richness (median **34** unique compounds, P90 **75**, max **152**) correlates strongly with **Chloride (ρ = +0.558)**, **Orthophosphate (ρ = +0.478)**, **Nitrate (ρ = +0.443)**, and **poorer WHPT ASPT scores (ρ = −0.477)**.
- **Bioavailability protects against dissolved metals:** Although dissolved metals are routinely detected, only **0.3%–3.9%** of sites exceed UK WFD annual average **BLM bioavailable** EQS thresholds. Dissolved Organic Carbon (DOC) strongly reduces bioavailable fractions for **Copper (median 7.4% bioavailable; ρ = −0.918)**, **Lead (20.7%; ρ = −0.918)**, **Zinc (40.5%; ρ = −0.910)**, and **Nickel (41.6%; ρ = −0.863)**.

### 5. Water Chemistry and Physical Habitat Jointly Govern River Ecology
Multivariate PCA/K-Means typology (1,327 complete-chemistry sites; PC1–PC3 capture 70.3% of variance) identifies **four distinct English river archetypes**:
1. **Soft-Water Peaty Upland (28.6%, n = 380):** Low alkalinity (41 mg/L), very low PO₄ (0.012 mg/L), highest WHPT ASPT (**6.76**), natural channels (HMS **300**).
2. **Calcareous Lowland (37.6%, n = 499):** High alkalinity (210 mg/L), moderate PO₄ (0.050 mg/L), high NO₃ (4.66 mg/L), WHPT ASPT **5.73**, HMS **1,275**.
3. **DOC-Rich / Lowland Fen & Slow (30.2%, n = 401):** Elevated PO₄ (0.140 mg/L), highest NO₃ (5.58 mg/L), high DOC (5.8 mg/L), depressed WHPT ASPT (**4.45**), heavily modified channels (HMS **2,797**).
4. **Nutrient & Urban-Stressed (3.5%, n = 47):** Extreme PO₄ (0.230 mg/L), highest DOC (8.0 mg/L), lowest WHPT ASPT (**3.54**), most heavily modified channels (HMS **3,017**).

Cross-validated Random Forest modelling (5-fold CV) demonstrates why **chemical clean-up alone cannot fully restore rivers**:
- For **macroinvertebrates (`WHPT ASPT`, n = 959)**: Chemistry alone achieves **R² = 0.746** (Ridge 0.701); Habitat & Bed Silt alone achieves **R² = 0.613**; **combining both achieves R² = 0.806** (MAE = 0.404). Top independent predictors are **Conductivity, DO (%), HQA Habitat Quality, Ammoniacal N, and Bed Silt (%)**.
- For **macrophytes (`RMNI`, n = 921)**: Chemistry alone achieves **R² = 0.689**; Habitat & Silt alone achieves **R² = 0.469**; **combined achieves R² = 0.728**.

---

## 4. Strategic Implications for Policy & Catchment Management

1. **Prioritise Summer Low-Flow Resilience in AMP8 Wastewater Investment**
   With water companies embarking on major five-year investment programmes (AMP8), phosphorus stripping and storm-overflow mitigation should be targeted toward catchments experiencing severe summer low-flow dilution failure — notably **Thames, Severn, and Anglian**. As **2022** demonstrated, climate-driven droughts can spike summer Orthophosphate by **+67%** relative to wet years even without increases in effluent volume.

2. **Target Diffuse Agricultural Runoff & Herbicides**
   Arable catchments record **55× higher median Nitrate** (6.03 mg/L vs 0.11 mg/L on moorland) and **20× higher Orthophosphate** (0.076 vs 0.004 mg/L). Coupled with confirmed **Glyphosate > 0.1 µg/L at 52.9% of sites** (peak 83 µg/L) and **AMPA at 52.2%**, agricultural interventions (Landscape Recovery Schemes, winter cover crops, buffer strips, reduced tillage near watercourses, and herbicide stewardship) are essential to tackle winter/autumn nutrient and pesticide pathways.

3. **Modernise Monitoring & Regulation for Chemical Cocktails**
   Because 98.6% of GC-MS screened sites contain mixtures of PAHs, sewage markers, pharmaceuticals, and flame retardants — and mixture richness correlates sharply with biological decline — substance-by-substance compliance checks miss cumulative mixture toxicity. Prioritising non-target/broad-screen surveillance and upstream source control (e.g., road runoff SuDS for PAHs, wastewater advanced treatment for pharmaceuticals/flame retardants) will address emerging risk.

4. **Couple Chemical Remediation with Physical Habitat Restoration**
   Over-deepened, straightened, and silted lowland rivers cannot recover high biodiversity from nutrient cuts alone. Physical habitat quality (HQA), channel modification (HMS), and bed siltation (`ρ = −0.689` vs WHPT ASPT) act alongside chemistry to constrain invertebrates. Catchment partnerships should bundle phosphorus reductions with re-meandering, woody debris, reconnection of floodplains, and fine-sediment traps.

5. **Scale Up Riparian Biosecurity**
   **Himalayan balsam** is now present on **one-third (33.3%) of all surveyed English RHS reaches** — exceeding **52.9% in the North West** and **40.6% in Humber**. Because dense stands die back in winter leaving bare, eroding banks, balsam directly worsens river siltation and requires coordinated catchment-wide biocontrol/clearance.

6. **Safeguard Analytical Consistency Ahead of the 2029 NCEA Baseline**
   **11 determinands** across the full archive exhibited inter-annual median LOD shifts ≥ 1.5× (including Dissolved Aluminium, Orthophosphate, Dissolved Copper, and Total Nitrogen). Preserving stable limits of detection, expanding LC-MS coverage beyond the current 13 sites, and completing the full 5-year panel cycle by 2029 will make the RSN England’s gold-standard long-term trend barometer.

---

*Data Source: Environment Agency / Defra — River Surveillance Network Analysis Ready Data (NCEA), Open Government Licence v3.0. © Environment Agency copyright and/or database right 2025.*
