"""Step 3: Seven-module statistical and spatial analysis of NCEA RSN ARD (2021-2024).

Outputs:
- data/processed/analysis_results.json (sanitised, zero NaN/Infinity)
- data/processed/tables/*.csv (reproducible summary tables)
"""

from __future__ import annotations

import json
import math
from itertools import combinations
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats
from sklearn.cluster import KMeans
from sklearn.decomposition import PCA
from sklearn.ensemble import RandomForestRegressor
from sklearn.inspection import permutation_importance
from sklearn.linear_model import Ridge
from sklearn.metrics import mean_absolute_error, r2_score, silhouette_score
from sklearn.model_selection import KFold
from sklearn.preprocessing import StandardScaler
from statsmodels.stats.multitest import multipletests

ROOT_DIR = Path(__file__).resolve().parents[1]
PROC_DIR = ROOT_DIR / "data" / "processed"
TABLES_DIR = PROC_DIR / "tables"

CORE_DETS = {
    "0180": ("Orthophosphate (as P)", "mg/L"),
    "0348": ("Total Phosphorus (as P)", "mg/L"),
    "0111": ("Ammoniacal Nitrogen (as N)", "mg/L"),
    "0119": ("Un-ionised Ammonia (as N)", "mg/L"),
    "0117": ("Nitrate (as N)", "mg/L"),
    "0118": ("Nitrite (as N)", "mg/L"),
    "0116": ("Total Oxidised Nitrogen (as N)", "mg/L"),
    "9686": ("Total Nitrogen (as N)", "mg/L"),
    "9901": ("Dissolved Oxygen (% sat)", "%"),
    "9924": ("Dissolved Oxygen (as O2)", "mg/L"),
    "0076": ("Water Temperature", "°C"),
    "0061": ("pH", "pH"),
    "0077": ("Conductivity (25°C)", "µS/cm"),
    "0301": ("Dissolved Organic Carbon", "mg/L"),
    "0162": ("Alkalinity (as CaCO3)", "mg/L"),
    "0172": ("Chloride", "mg/L"),
    "0182": ("Silica, Reactive (as SiO2)", "mg/L"),
}

METAL_DETS = {
    "4821": ("Copper (BLM Bioavailable)", "µg/L"),
    "4822": ("Zinc (BLM Bioavailable)", "µg/L"),
    "3878": ("Nickel (BLM Bioavailable)", "µg/L"),
    "3377": ("Lead (BLM Bioavailable)", "µg/L"),
    "4820": ("Manganese (BLM Bioavailable)", "µg/L"),
    "6450": ("Copper (Dissolved)", "µg/L"),
    "3408": ("Zinc (Dissolved)", "µg/L"),
    "3410": ("Nickel (Dissolved)", "µg/L"),
    "0052": ("Lead (Dissolved)", "µg/L"),
    "0106": ("Cadmium (Dissolved)", "µg/L"),
    "6458": ("Manganese (Dissolved)", "µg/L"),
    "6460": ("Iron (Dissolved)", "µg/L"),
    "6037": ("Aluminium (Dissolved)", "µg/L"),
}

HERBICIDE_DETS = {
    "3007": ("Glyphosate", "µg/L"),
    "7125": ("AMPA", "µg/L"),
}

ALL_TARGET_DETS = {**CORE_DETS, **METAL_DETS, **HERBICIDE_DETS}

BLM_EQS = {
    "4821": ("Copper (BLM)", 1.0, "µg/L"),
    "4822": ("Zinc (BLM)", 10.9, "µg/L"),
    "3878": ("Nickel (BLM)", 4.0, "µg/L"),
    "3377": ("Lead (BLM)", 1.2, "µg/L"),
    "4820": ("Manganese (BLM)", 123.0, "µg/L"),
}

SEASON_ORDER = ["Winter (DJF)", "Spring (MAM)", "Summer (JJA)", "Autumn (SON)"]


def clean_json(obj):
    """Recursively convert numpy types and replace NaN/Inf with None."""
    if isinstance(obj, dict):
        return {str(k): clean_json(v) for k, v in obj.items()}
    if isinstance(obj, (list, tuple)):
        return [clean_json(v) for v in obj]
    if isinstance(obj, (np.bool_, bool)):
        return bool(obj)
    if isinstance(obj, (np.integer, int)):
        return int(obj)
    if isinstance(obj, (np.floating, float)):
        v = float(obj)
        if math.isnan(v) or math.isinf(v):
            return None
        return round(v, 6)
    return obj


def bootstrap_median_ci(values: np.ndarray, n_boot: int = 1000, seed: int = 42) -> tuple[float, float]:
    vals = np.asarray(values, dtype=float)
    vals = vals[np.isfinite(vals)]
    if len(vals) == 0:
        return (np.nan, np.nan)
    if len(vals) == 1:
        return (float(vals[0]), float(vals[0]))
    rng = np.random.default_rng(seed)
    idx = rng.integers(0, len(vals), size=(n_boot, len(vals)))
    meds = np.median(vals[idx], axis=1)
    lo, hi = np.percentile(meds, [2.5, 97.5])
    return (float(lo), float(hi))


def rround(val, ndigits: int = 4):
    if val is None or (isinstance(val, float) and (math.isnan(val) or math.isinf(val))):
        return None
    return round(float(val), ndigits)


def main() -> int:
    TABLES_DIR.mkdir(parents=True, exist_ok=True)
    results: dict = {
        "metadata": {
            "dataset_name": "NCEA River Surveillance Network Analysis Ready Data (Open)",
            "dataset_url": "https://environment.data.gov.uk/dataset/21763290-f395-4ca1-bcf6-884c2e7548d4",
            "licence": "Open Government Licence v3.0",
            "attribution": "© Environment Agency copyright and/or database right 2025. All rights reserved.",
            "monitoring_period": "2021–2024",
            "caveat_short": (
                "Partial 5-year panel cycle release (experimental baseline). "
                "Benchmarks are indicative screening thresholds, NOT statutory WFD waterbody classifications."
            ),
        }
    }

    print("[load] Reading prepared tables ...")
    sites = pd.read_csv(PROC_DIR / "sites_master.csv")
    wq = pd.read_pickle(PROC_DIR / "wq_clean.pkl")
    eco = pd.read_csv(PROC_DIR / "ecology_site_summary.csv")
    lcms = pd.read_csv(PROC_DIR / "lcms_gcms_clean.csv", low_memory=False)
    censor_df = pd.read_csv(PROC_DIR / "wq_censoring_audit.csv")
    qa_audit = json.loads((PROC_DIR / "qa_audit.json").read_text(encoding="utf-8"))

    # Precompute site-level chemistry aggregations (mid, low, high)
    wq_target = wq[wq["det_code"].isin(ALL_TARGET_DETS.keys())].copy()
    site_med_mid = wq_target.pivot_table(index="network_id", columns="det_code", values="val_mid", aggfunc="median")
    site_mean_mid = wq_target.pivot_table(index="network_id", columns="det_code", values="val_mid", aggfunc="mean")
    site_mean_low = wq_target.pivot_table(index="network_id", columns="det_code", values="val_low", aggfunc="mean")
    site_mean_high = wq_target.pivot_table(index="network_id", columns="det_code", values="val_high", aggfunc="mean")
    site_p90_mid = wq_target.pivot_table(index="network_id", columns="det_code", values="val_mid", aggfunc=lambda s: np.percentile(s, 90))
    site_p90_low = wq_target.pivot_table(index="network_id", columns="det_code", values="val_low", aggfunc=lambda s: np.percentile(s, 90))
    site_p90_high = wq_target.pivot_table(index="network_id", columns="det_code", values="val_high", aggfunc=lambda s: np.percentile(s, 90))
    site_p10_mid = wq_target.pivot_table(index="network_id", columns="det_code", values="val_mid", aggfunc=lambda s: np.percentile(s, 10))
    site_p05_mid = wq_target.pivot_table(index="network_id", columns="det_code", values="val_mid", aggfunc=lambda s: np.percentile(s, 5))
    site_p95_mid = wq_target.pivot_table(index="network_id", columns="det_code", values="val_mid", aggfunc=lambda s: np.percentile(s, 95))
    site_max_mid = wq_target.pivot_table(index="network_id", columns="det_code", values="val_mid", aggfunc="max")

    # =========================================================================
    # MODULE 1: Network Architecture & QA Audit
    # =========================================================================
    print("[M1] Network architecture & QA audit ...")
    wq_sites_set = set(wq["network_id"].unique())
    inv_sites_set = set(eco.loc[eco["whpt_aspt"].notna(), "network_id"])
    mac_sites_set = set(eco.loc[eco["rmni"].notna(), "network_id"])
    dia_sites_set = set(eco.loc[eco["dia_pct_organic_tolerant"].notna(), "network_id"])
    rhs_sites_set = set(eco.loc[eco["hms_score"].notna(), "network_id"])
    lcms_det_sites_set = set(lcms["network_id"].unique())
    # Screened sites from det 4994 / 7299 (already tracked in qa_audit)

    # Panel coverage by year
    panel_year = (
        wq.merge(sites[["network_id", "current_panel"]], on="network_id", how="left")
        .groupby(["current_panel", "year"])["network_id"]
        .nunique()
        .unstack(fill_value=0)
    )
    panel_year_list = []
    for p in sorted(sites["current_panel"].unique()):
        row = {"panel": p, "total_sites": int((sites["current_panel"] == p).sum())}
        for yr in [2021, 2022, 2023, 2024]:
            row[str(yr)] = int(panel_year.loc[p, yr]) if p in panel_year.index and yr in panel_year.columns else 0
        panel_year_list.append(row)

    key_censor = censor_df[censor_df["det_code"].isin([str(k).zfill(4) for k in ALL_TARGET_DETS] + [int(k) for k in ALL_TARGET_DETS])].copy()
    key_censor["det_code_str"] = key_censor["det_code"].astype(str).str.zfill(4)
    key_censor = key_censor[key_censor["det_code_str"].isin(ALL_TARGET_DETS)]
    key_censor["label"] = key_censor["det_code_str"].map(lambda c: ALL_TARGET_DETS[c][0])
    lod_shift_examples = key_censor.sort_values("pct_censored", ascending=False)[
        ["det_code_str", "label", "unit", "n_records", "pct_censored", "median_lod", "pct_lt_2021", "pct_lt_2022", "pct_lt_2023", "pct_lt_2024", "lod_shift_ratio", "lod_shift_flag"]
    ].to_dict(orient="records")

    results["module1_network_qa"] = {
        "total_network_sites": int(len(sites)),
        "active_sites": int((sites["site_status"] == "Active").sum()),
        "retired_sites": int((sites["site_status"] == "Retired").sum()),
        "coverage_counts": {
            "water_quality_sites": len(wq_sites_set),
            "macroinvertebrate_bio_sites": len(inv_sites_set),
            "macrophyte_sites": len(mac_sites_set),
            "diatom_sites": len(dia_sites_set),
            "rhs_habitat_sites": len(rhs_sites_set),
            "gcms_screened_sites_4994": qa_audit["screening_denominators"]["gcms_4994_sites"],
            "lcms_screened_sites_7299": qa_audit["screening_denominators"]["lcms_7299_sites"],
            "sites_with_lcms_gcms_detections": len(lcms_det_sites_set),
        },
        "panel_by_year": panel_year_list,
        "rbd_site_counts": [
            {"rbd": k, "total_sites": int(v), "wq_sites": int(sites[(sites["rbd_name"] == k) & (sites["network_id"].isin(wq_sites_set))].shape[0])}
            for k, v in sites["rbd_name"].value_counts().items()
        ],
        "qa_audit": qa_audit,
        "censoring_summary_key_dets": lod_shift_examples,
    }

    # =========================================================================
    # MODULE 2: National Water Quality Baseline & Indicative Screening Benchmarks
    # =========================================================================
    print("[M2] National baseline & indicative screening benchmarks ...")
    det_summary_rows = []
    for code, (label, unit) in ALL_TARGET_DETS.items():
        if code not in site_med_mid.columns:
            continue
        sub = wq_target[wq_target["det_code"] == code]
        smid = site_med_mid[code].dropna()
        slow = site_mean_low[code].dropna() if code in site_mean_low.columns else pd.Series(dtype=float)
        shigh = site_mean_high[code].dropna() if code in site_mean_high.columns else pd.Series(dtype=float)
        smean_mid = site_mean_mid[code].dropna()
        ci_lo, ci_hi = bootstrap_median_ci(smid.values, n_boot=1000, seed=42)
        group = "Core Physicochemical & Nutrients" if code in CORE_DETS else ("Metals (BLM & Dissolved)" if code in METAL_DETS else "Herbicides")
        rec = {
            "det_code": code,
            "label": label,
            "unit": unit,
            "group": group,
            "n_sites": int(len(smid)),
            "n_samples": int(len(sub)),
            "pct_censored": rround(100.0 * float(sub["is_censored"].mean()), 2),
            "site_p10": rround(np.percentile(smid, 10), 4),
            "site_p25": rround(np.percentile(smid, 25), 4),
            "site_median": rround(np.median(smid), 4),
            "median_ci_low": rround(ci_lo, 4),
            "median_ci_high": rround(ci_hi, 4),
            "site_p75": rround(np.percentile(smid, 75), 4),
            "site_p90": rround(np.percentile(smid, 90), 4),
            "site_mean_of_means_low": rround(np.mean(slow), 4) if len(slow) else None,
            "site_mean_of_means_mid": rround(np.mean(smean_mid), 4) if len(smean_mid) else None,
            "site_mean_of_means_high": rround(np.mean(shigh), 4) if len(shigh) else None,
        }
        det_summary_rows.append(rec)

    det_summary_df = pd.DataFrame(det_summary_rows)
    det_summary_df.to_csv(TABLES_DIR / "national_determinand_summary.csv", index=False)

    # Indicative screening benchmarks per site
    bench_df = sites[["network_id", "rbd_name", "mancat_name", "current_panel", "lat", "lon"]].copy()
    bench_df["alk_mean"] = bench_df["network_id"].map(site_mean_mid.get("0162"))
    bench_df["alk_med"] = bench_df["network_id"].map(site_med_mid.get("0162"))

    # Orthophosphate alkalinity-stratified indicative boundary (<50: 0.05, 50-200: 0.07, >200: 0.10 mg/L)
    def po4_thresh(alk):
        if pd.isna(alk):
            return 0.07
        if alk < 50:
            return 0.05
        if alk <= 200:
            return 0.07
        return 0.10

    def nh4_thresh(alk):
        if pd.isna(alk):
            return 0.60
        return 0.30 if alk < 50 else 0.60

    bench_df["po4_thresh"] = bench_df["alk_mean"].map(po4_thresh)
    bench_df["nh4_thresh"] = bench_df["alk_mean"].map(nh4_thresh)

    for bound, smean_tbl, sp90_tbl in [
        ("low", site_mean_low, site_p90_low),
        ("mid", site_mean_mid, site_p90_mid),
        ("high", site_mean_high, site_p90_high),
    ]:
        bench_df[f"po4_mean_{bound}"] = bench_df["network_id"].map(smean_tbl.get("0180"))
        bench_df[f"no3_mean_{bound}"] = bench_df["network_id"].map(smean_tbl.get("0117"))
        bench_df[f"nh4_p90_{bound}"] = bench_df["network_id"].map(sp90_tbl.get("0111"))
        for mcode in BLM_EQS:
            bench_df[f"blm_{mcode}_mean_{bound}"] = bench_df["network_id"].map(smean_tbl.get(mcode))
        bench_df[f"gly_max_{bound}"] = bench_df["network_id"].map(
            wq_target[wq_target["det_code"] == "3007"].groupby("network_id")[f"val_{bound}"].max()
        )
        bench_df[f"ampa_max_{bound}"] = bench_df["network_id"].map(
            wq_target[wq_target["det_code"] == "7125"].groupby("network_id")[f"val_{bound}"].max()
        )

    bench_df["do_p10_mid"] = bench_df["network_id"].map(site_p10_mid.get("9901"))
    bench_df["ph_p05_mid"] = bench_df["network_id"].map(site_p05_mid.get("0061"))
    bench_df["ph_p95_mid"] = bench_df["network_id"].map(site_p95_mid.get("0061"))

    # Exceedance flags (mid primary + low/high sensitivity)
    def calc_bench(name, category, threshold_label, series_low, series_mid, series_high, fn):
        valid_mid = series_mid.notna()
        n = int(valid_mid.sum())
        if n == 0:
            return None
        ex_mid = fn(series_mid[valid_mid])
        ex_low = fn(series_low[series_low.notna()]) if series_low is not None else ex_mid
        ex_high = fn(series_high[series_high.notna()]) if series_high is not None else ex_mid
        return {
            "id": name,
            "label": name,
            "category": category,
            "threshold": threshold_label,
            "n_sites": n,
            "n_exceed_mid": int(ex_mid.sum()),
            "pct_mid": rround(100.0 * float(ex_mid.mean()), 2),
            "pct_low": rround(100.0 * float(ex_low.mean()), 2),
            "pct_high": rround(100.0 * float(ex_high.mean()), 2),
        }

    benchmarks = [
        calc_bench(
            "Orthophosphate > 0.05 mg/L P",
            "Nutrients",
            "Site mean > 0.05 mg/L (upland/sensitive)",
            bench_df["po4_mean_low"], bench_df["po4_mean_mid"], bench_df["po4_mean_high"],
            lambda s: s > 0.05,
        ),
        calc_bench(
            "Orthophosphate > Alk-Stratified",
            "Nutrients",
            "Site mean > 0.05/0.07/0.10 mg/L (by Alk)",
            bench_df["po4_mean_low"], bench_df["po4_mean_mid"], bench_df["po4_mean_high"],
            lambda s: s > bench_df.loc[s.index, "po4_thresh"],
        ),
        calc_bench(
            "Orthophosphate > 0.10 mg/L P",
            "Nutrients",
            "Site mean > 0.10 mg/L (lowland Good/Mod)",
            bench_df["po4_mean_low"], bench_df["po4_mean_mid"], bench_df["po4_mean_high"],
            lambda s: s > 0.10,
        ),
        calc_bench(
            "Nitrate > 5.0 mg/L N",
            "Nutrients",
            "Site mean > 5.0 mg/L N (eutrophic enrichment)",
            bench_df["no3_mean_low"], bench_df["no3_mean_mid"], bench_df["no3_mean_high"],
            lambda s: s > 5.0,
        ),
        calc_bench(
            "Nitrate > 11.3 mg/L N (50 mg/L NO3)",
            "Nutrients",
            "Site mean > 11.3 mg/L N (NVZ / drinking water)",
            bench_df["no3_mean_low"], bench_df["no3_mean_mid"], bench_df["no3_mean_high"],
            lambda s: s > 11.3,
        ),
        calc_bench(
            "Ammoniacal N > Alk-Stratified (P90)",
            "Organic & Ammonia",
            "Site P90 > 0.30/0.60 mg/L N (by Alk)",
            bench_df["nh4_p90_low"], bench_df["nh4_p90_mid"], bench_df["nh4_p90_high"],
            lambda s: s > bench_df.loc[s.index, "nh4_thresh"],
        ),
        calc_bench(
            "Ammoniacal N > 0.30 mg/L N (P90)",
            "Organic & Ammonia",
            "Site P90 > 0.30 mg/L N (upland/sensitive)",
            bench_df["nh4_p90_low"], bench_df["nh4_p90_mid"], bench_df["nh4_p90_high"],
            lambda s: s > 0.30,
        ),
        calc_bench(
            "Dissolved Oxygen < 70% (P10)",
            "Oxygen & pH",
            "Site P10 < 70% sat (sensitive)",
            bench_df["do_p10_mid"], bench_df["do_p10_mid"], bench_df["do_p10_mid"],
            lambda s: s < 70.0,
        ),
        calc_bench(
            "Dissolved Oxygen < 60% (P10)",
            "Oxygen & pH",
            "Site P10 < 60% sat (lowland Good)",
            bench_df["do_p10_mid"], bench_df["do_p10_mid"], bench_df["do_p10_mid"],
            lambda s: s < 60.0,
        ),
        calc_bench(
            "pH outside 6.0–9.0 (P5/P95)",
            "Oxygen & pH",
            "Site P5 < 6.0 or P95 > 9.0",
            bench_df["ph_p05_mid"], bench_df["ph_p05_mid"], bench_df["ph_p95_mid"],
            lambda s: (bench_df.loc[s.index, "ph_p05_mid"] < 6.0) | (bench_df.loc[s.index, "ph_p95_mid"] > 9.0),
        ),
    ]
    # Note: fix pH low/high to match mid exactly (minimal censoring)
    ph_valid = bench_df["ph_p05_mid"].notna() & bench_df["ph_p95_mid"].notna()
    ph_ex = (bench_df.loc[ph_valid, "ph_p05_mid"] < 6.0) | (bench_df.loc[ph_valid, "ph_p95_mid"] > 9.0)
    benchmarks[-1] = {
        "id": "pH outside 6.0–9.0 (P5/P95)",
        "label": "pH outside 6.0–9.0 (P5/P95)",
        "category": "Oxygen & pH",
        "threshold": "Site P5 < 6.0 or P95 > 9.0",
        "n_sites": int(ph_valid.sum()),
        "n_exceed_mid": int(ph_ex.sum()),
        "pct_mid": rround(100.0 * float(ph_ex.mean()), 2),
        "pct_low": rround(100.0 * float(ph_ex.mean()), 2),
        "pct_high": rround(100.0 * float(ph_ex.mean()), 2),
    }

    # BLM Bioavailable Metal EQS
    blm_results = []
    for mcode, (mlabel, eqs, unit) in BLM_EQS.items():
        b = calc_bench(
            f"{mlabel} > {eqs} {unit}",
            "BLM Metals",
            f"Site mean > {eqs} {unit} (AA EQS)",
            bench_df[f"blm_{mcode}_mean_low"], bench_df[f"blm_{mcode}_mean_mid"], bench_df[f"blm_{mcode}_mean_high"],
            lambda s, thr=eqs: s > thr,
        )
        if b:
            b["det_code"] = mcode
            b["eqs_value"] = eqs
            b["unit"] = unit
            sub_m = wq_target[wq_target["det_code"] == mcode]
            b["pct_censored"] = rround(100.0 * float(sub_m["is_censored"].mean()), 2)
            benchmarks.append(b)
            blm_results.append(b)

    # Glyphosate & AMPA detection & 0.1 ug/L exceedance
    herb_stats = []
    for hcode, (hlabel, hunit) in HERBICIDE_DETS.items():
        sub_h = wq_target[wq_target["det_code"] == hcode]
        if len(sub_h) == 0:
            continue
        site_det = sub_h.groupby("network_id")["is_censored"].apply(lambda s: (~s).any())
        site_ex01_mid = sub_h.groupby("network_id")["val_mid"].apply(lambda s: (s > 0.1).any())
        site_ex01_low = sub_h.groupby("network_id")["val_low"].apply(lambda s: (s > 0.1).any())
        site_ex01_high = sub_h.groupby("network_id")["val_high"].apply(lambda s: (s > 0.1).any())
        rec = {
            "det_code": hcode,
            "label": hlabel,
            "n_sites": int(len(site_det)),
            "n_samples": int(len(sub_h)),
            "pct_samples_censored": rround(100.0 * float(sub_h["is_censored"].mean()), 2),
            "pct_sites_detected": rround(100.0 * float(site_det.mean()), 2),
            "pct_sites_gt_01_mid": rround(100.0 * float(site_ex01_mid.mean()), 2),
            "pct_sites_gt_01_low": rround(100.0 * float(site_ex01_low.mean()), 2),
            "pct_sites_gt_01_high": rround(100.0 * float(site_ex01_high.mean()), 2),
            "max_detected": rround(float(sub_h.loc[~sub_h["is_censored"], "meas_num"].max()), 3) if (~sub_h["is_censored"]).any() else None,
        }
        herb_stats.append(rec)
        benchmarks.append({
            "id": f"{hlabel} > 0.1 µg/L (any sample)",
            "label": f"{hlabel} > 0.1 µg/L (max)",
            "category": "Herbicides",
            "threshold": "Any sample > 0.1 µg/L (DW limit)",
            "n_sites": int(len(site_det)),
            "n_exceed_mid": int(site_ex01_mid.sum()),
            "pct_mid": rround(100.0 * float(site_ex01_mid.mean()), 2),
            "pct_low": rround(100.0 * float(site_ex01_low.mean()), 2),
            "pct_high": rround(100.0 * float(site_ex01_high.mean()), 2),
        })

    # Core 5-stressor co-exceedance per site (PO4 alk-strat, NO3>5, NH4 alk-strat P90, DO<60 P10, pH 6-9)
    bench_df["f_po4"] = (bench_df["po4_mean_mid"] > bench_df["po4_thresh"]).where(bench_df["po4_mean_mid"].notna())
    bench_df["f_no3"] = (bench_df["no3_mean_mid"] > 5.0).where(bench_df["no3_mean_mid"].notna())
    bench_df["f_nh4"] = (bench_df["nh4_p90_mid"] > bench_df["nh4_thresh"]).where(bench_df["nh4_p90_mid"].notna())
    bench_df["f_do"] = (bench_df["do_p10_mid"] < 60.0).where(bench_df["do_p10_mid"].notna())
    bench_df["f_ph"] = ((bench_df["ph_p05_mid"] < 6.0) | (bench_df["ph_p95_mid"] > 9.0)).where(ph_valid)

    core_flags = ["f_po4", "f_no3", "f_nh4", "f_do", "f_ph"]
    flag_labels = {
        "f_po4": "Orthophosphate (alk-strat.)",
        "f_no3": "Nitrate > 5 mg/L N",
        "f_nh4": "Ammoniacal N (P90 alk-strat.)",
        "f_do": "Dissolved O₂ (P10 < 60%)",
        "f_ph": "pH outside 6–9",
    }
    complete_core = bench_df.dropna(subset=core_flags).copy()
    for c in core_flags:
        complete_core[c] = complete_core[c].astype(int)
    complete_core["stressor_count"] = complete_core[core_flags].sum(axis=1)
    bench_df["stressor_count"] = bench_df["network_id"].map(complete_core.set_index("network_id")["stressor_count"])

    stressor_dist = []
    for k in range(0, 5):
        if k < 4:
            cnt = int((complete_core["stressor_count"] == k).sum())
            label = f"{k} stressors" if k != 1 else "1 stressor"
        else:
            cnt = int((complete_core["stressor_count"] >= 4).sum())
            label = "4–5 stressors"
        stressor_dist.append({
            "bucket": label,
            "count": cnt,
            "pct": rround(100.0 * cnt / len(complete_core), 2),
        })

    pair_counts = []
    for a, b in combinations(core_flags, 2):
        both = int(((complete_core[a] == 1) & (complete_core[b] == 1)).sum())
        pair_counts.append({
            "pair": f"{flag_labels[a]} + {flag_labels[b]}",
            "count": both,
            "pct": rround(100.0 * both / len(complete_core), 2),
        })
    pair_counts.sort(key=lambda x: x["count"], reverse=True)

    results["module2_national_baseline"] = {
        "determinands": det_summary_rows,
        "benchmarks": [b for b in benchmarks if b is not None],
        "herbicides": herb_stats,
        "multi_stressor": {
            "n_sites_assessed": int(len(complete_core)),
            "criteria": [flag_labels[c] for c in core_flags],
            "distribution": stressor_dist,
            "pct_zero_stressors": rround(100.0 * float((complete_core["stressor_count"] == 0).mean()), 2),
            "pct_two_plus": rround(100.0 * float((complete_core["stressor_count"] >= 2).mean()), 2),
            "top_pairs": pair_counts[:6],
        },
    }

    # =========================================================================
    # MODULE 3: Spatial Geography & Regional Disparities (10 RBDs + ManCats)
    # =========================================================================
    print("[M3] Spatial geography & RBD comparisons ...")
    site_all = sites[["network_id", "rbd_name", "mancat_name", "opcat_name", "ea_area_name_wm", "waterbody_name", "current_panel", "site_status", "lat", "lon"]].copy()
    for code in ["0180", "0348", "0111", "0117", "9901", "0076", "0061", "0077", "0301", "0162", "0172", "0182", "4821", "4822", "3878", "3377", "4820"]:
        if code in site_med_mid.columns:
            site_all[f"med_{code}"] = site_all["network_id"].map(site_med_mid[code])
    site_all["mean_0180"] = site_all["network_id"].map(site_mean_mid.get("0180"))
    site_all["mean_0117"] = site_all["network_id"].map(site_mean_mid.get("0117"))
    site_all["p90_0111"] = site_all["network_id"].map(site_p90_mid.get("0111"))
    site_all["p10_9901"] = site_all["network_id"].map(site_p10_mid.get("9901"))
    site_all["stressor_count"] = site_all["network_id"].map(bench_df.set_index("network_id")["stressor_count"])
    site_all["po4_exceed"] = site_all["network_id"].map(bench_df.set_index("network_id")["f_po4"])
    site_all["no3_exceed"] = site_all["network_id"].map(bench_df.set_index("network_id")["f_no3"])
    site_all["nh4_exceed"] = site_all["network_id"].map(bench_df.set_index("network_id")["f_nh4"])
    site_all = site_all.merge(eco, on="network_id", how="left")

    # Add LCMS/GCMS unique compound richness per site
    site_rich = lcms.groupby("network_id")["compound_name"].nunique().rename("cocktail_richness")
    site_all = site_all.merge(site_rich, on="network_id", how="left")

    rbd_rows = []
    for rbd, grp in site_all.groupby("rbd_name"):
        po4 = grp["med_0180"].dropna()
        no3 = grp["med_0117"].dropna()
        nh4 = grp["med_0111"].dropna()
        do_ = grp["med_9901"].dropna()
        doc = grp["med_0301"].dropna()
        cond = grp["med_0077"].dropna()
        alk = grp["med_0162"].dropna()
        whpt = grp["whpt_aspt"].dropna()
        rmni = grp["rmni"].dropna()
        hms = grp["hms_score"].dropna()
        po4_ex = grp["po4_exceed"].dropna()
        no3_ex = grp["no3_exceed"].dropna()
        nh4_ex = grp["nh4_exceed"].dropna()
        sc = grp["stressor_count"].dropna()
        rbd_rows.append({
            "rbd": rbd,
            "n_total_sites": int(len(grp)),
            "n_wq_sites": int(po4.shape[0]),
            "n_inv_sites": int(whpt.shape[0]),
            "n_mac_sites": int(rmni.shape[0]),
            "n_rhs_sites": int(hms.shape[0]),
            "low_n_flag": bool(len(grp) < 10),
            "po4_median": rround(po4.median(), 4) if len(po4) else None,
            "po4_q25": rround(po4.quantile(0.25), 4) if len(po4) else None,
            "po4_q75": rround(po4.quantile(0.75), 4) if len(po4) else None,
            "po4_exceed_pct": rround(100.0 * po4_ex.mean(), 1) if len(po4_ex) else None,
            "no3_median": rround(no3.median(), 3) if len(no3) else None,
            "no3_q25": rround(no3.quantile(0.25), 3) if len(no3) else None,
            "no3_q75": rround(no3.quantile(0.75), 3) if len(no3) else None,
            "no3_exceed_pct": rround(100.0 * no3_ex.mean(), 1) if len(no3_ex) else None,
            "nh4_median": rround(nh4.median(), 4) if len(nh4) else None,
            "nh4_exceed_pct": rround(100.0 * nh4_ex.mean(), 1) if len(nh4_ex) else None,
            "do_median": rround(do_.median(), 2) if len(do_) else None,
            "doc_median": rround(doc.median(), 2) if len(doc) else None,
            "cond_median": rround(cond.median(), 1) if len(cond) else None,
            "alk_median": rround(alk.median(), 1) if len(alk) else None,
            "whpt_aspt_median": rround(whpt.median(), 2) if len(whpt) else None,
            "rmni_median": rround(rmni.median(), 2) if len(rmni) else None,
            "hms_median": rround(hms.median(), 1) if len(hms) else None,
            "stressor_mean": rround(sc.mean(), 2) if len(sc) else None,
            "balsam_pct": rround(100.0 * grp["balsam_present"].dropna().mean(), 1) if grp["balsam_present"].notna().any() else None,
        })
    rbd_df = pd.DataFrame(rbd_rows).sort_values("po4_median", ascending=False)
    rbd_df.to_csv(TABLES_DIR / "rbd_summary.csv", index=False)

    # Kruskal-Wallis across 9 major RBDs (excluding Dee n=3)
    kw_tests = []
    major_sites = site_all[site_all["rbd_name"] != "Dee"]
    for col, label in [
        ("med_0180", "Orthophosphate"),
        ("med_0117", "Nitrate"),
        ("med_0111", "Ammoniacal Nitrogen"),
        ("med_9901", "Dissolved Oxygen (%)"),
        ("med_0301", "DOC"),
        ("med_0077", "Conductivity"),
        ("med_0162", "Alkalinity"),
        ("whpt_aspt", "WHPT ASPT"),
        ("rmni", "RMNI (Macrophytes)"),
        ("hms_score", "RHS Habitat Mod. Score"),
    ]:
        groups = [g[col].dropna().values for _, g in major_sites.groupby("rbd_name") if g[col].dropna().shape[0] > 0]
        k = len(groups)
        n_tot = sum(len(g) for g in groups)
        H, pval = stats.kruskal(*groups)
        eps2 = (H - k + 1) / (n_tot - k) if n_tot > k else np.nan
        kw_tests.append({
            "metric": label,
            "col": col,
            "k_rbds": k,
            "n_sites": int(n_tot),
            "H_stat": rround(H, 2),
            "p_value": float(f"{pval:.3e}"),
            "epsilon_sq": rround(max(0.0, eps2), 3),
        })

    # Geographic gradients (Spearman with lat/lon)
    grad_rows = []
    for col, label in [
        ("med_0180", "Orthophosphate"),
        ("med_0117", "Nitrate"),
        ("med_0111", "Ammoniacal N"),
        ("med_0162", "Alkalinity"),
        ("med_0077", "Conductivity"),
        ("med_0301", "DOC"),
        ("whpt_aspt", "WHPT ASPT"),
        ("rmni", "RMNI"),
    ]:
        sub_lon = site_all[["lon", col]].dropna()
        sub_lat = site_all[["lat", col]].dropna()
        r_lon, p_lon = stats.spearmanr(sub_lon["lon"], sub_lon[col])
        r_lat, p_lat = stats.spearmanr(sub_lat["lat"], sub_lat[col])
        grad_rows.append({
            "metric": label,
            "rho_east_west": rround(r_lon, 3),
            "p_east_west": float(f"{p_lon:.3e}"),
            "rho_north_south": rround(r_lat, 3),
            "p_north_south": float(f"{p_lat:.3e}"),
        })

    # Management Catchments (n >= 5 WQ sites)
    mancat_rows = []
    for mc, grp in site_all.groupby("mancat_name"):
        po4 = grp["med_0180"].dropna()
        if len(po4) < 5:
            continue
        mancat_rows.append({
            "mancat": mc,
            "rbd": str(grp["rbd_name"].mode().iloc[0]),
            "n_sites": int(len(po4)),
            "po4_median": rround(po4.median(), 4),
            "no3_median": rround(grp["med_0117"].dropna().median(), 3) if grp["med_0117"].notna().any() else None,
            "nh4_median": rround(grp["med_0111"].dropna().median(), 4) if grp["med_0111"].notna().any() else None,
            "do_median": rround(grp["med_9901"].dropna().median(), 1) if grp["med_9901"].notna().any() else None,
            "whpt_aspt": rround(grp["whpt_aspt"].dropna().median(), 2) if grp["whpt_aspt"].notna().any() else None,
            "hms_median": rround(grp["hms_score"].dropna().median(), 0) if grp["hms_score"].notna().any() else None,
            "stressor_mean": rround(grp["stressor_count"].dropna().mean(), 2) if grp["stressor_count"].notna().any() else None,
        })
    mancat_df = pd.DataFrame(mancat_rows).sort_values("po4_median", ascending=False)
    mancat_df.to_csv(TABLES_DIR / "mancat_summary.csv", index=False)

    # =========================================================================
    # MODULE 4: Temporal Dynamics (Seasonality & Panel_00 Longitudinal)
    # =========================================================================
    print("[M4] Seasonality & Panel_00 paired longitudinal analysis ...")
    seas_dets = {
        "0180": ("Orthophosphate (as P)", "mg/L"),
        "0117": ("Nitrate (as N)", "mg/L"),
        "0111": ("Ammoniacal Nitrogen (as N)", "mg/L"),
        "0301": ("Dissolved Organic Carbon", "mg/L"),
        "9901": ("Dissolved Oxygen (% sat)", "%"),
        "0076": ("Water Temperature", "°C"),
        "0077": ("Conductivity (25°C)", "µS/cm"),
    }
    monthly_data = {}
    seasonal_data = {}
    for code, (label, unit) in seas_dets.items():
        sub = wq[wq["det_code"] == code]
        m_list = []
        for m in range(1, 13):
            mg = sub[sub["month"] == m]["val_mid"]
            m_list.append({
                "month": m,
                "n": int(len(mg)),
                "median": rround(mg.median(), 4),
                "q25": rround(mg.quantile(0.25), 4),
                "q75": rround(mg.quantile(0.75), 4),
            })
        monthly_data[code] = {"label": label, "unit": unit, "monthly": m_list}

        s_list = []
        for sname in SEASON_ORDER:
            sg = sub[sub["season"] == sname]["val_mid"]
            s_list.append({
                "season": sname,
                "n": int(len(sg)),
                "median": rround(sg.median(), 4),
                "q25": rround(sg.quantile(0.25), 4),
                "q75": rround(sg.quantile(0.75), 4),
            })
        seasonal_data[code] = {"label": label, "unit": unit, "seasonal": s_list}

    # Panel_00 Paired Longitudinal Analysis (strictly sites with data in ALL 4 years)
    p00_sites = set(sites.loc[sites["current_panel"] == "Panel_00", "network_id"])
    wq_p00 = wq[wq["network_id"].isin(p00_sites)].copy()
    longitudinal = []
    for code, (label, unit) in seas_dets.items():
        sub_p00 = wq_p00[wq_p00["det_code"] == code]
        piv = sub_p00.pivot_table(index="network_id", columns="year", values="val_mid", aggfunc="median")
        req_years = [2021, 2022, 2023, 2024]
        piv = piv.reindex(columns=req_years).dropna()
        if len(piv) < 10:
            continue
        stat_f, p_f = stats.friedmanchisquare(piv[2021], piv[2022], piv[2023], piv[2024])

        # Site-level Theil-Sen slopes across 4 years
        x_yrs = np.array(req_years, dtype=float)
        slopes = []
        for _, row in piv.iterrows():
            ts = stats.theilslopes(row.values, x_yrs)
            slopes.append(float(ts.slope))
        slopes_arr = np.array(slopes)

        # Also all-site annual medians (uncontrolled panel mix) for contrast
        sub_all = wq[wq["det_code"] == code]
        all_yr_meds = {str(yr): rround(sub_all[sub_all["year"] == yr].groupby("network_id")["val_mid"].median().median(), 4) for yr in req_years}
        p00_yr_meds = {str(yr): rround(piv[yr].median(), 4) for yr in req_years}
        p00_yr_q25 = {str(yr): rround(piv[yr].quantile(0.25), 4) for yr in req_years}
        p00_yr_q75 = {str(yr): rround(piv[yr].quantile(0.75), 4) for yr in req_years}

        # Summer (JJA) Panel_00 annual medians to highlight 2022 drought/heatwave
        sub_p00_jja = sub_p00[sub_p00["season"] == "Summer (JJA)"]
        piv_jja = sub_p00_jja.pivot_table(index="network_id", columns="year", values="val_mid", aggfunc="median").reindex(columns=req_years).dropna()
        p00_jja_meds = {str(yr): rround(piv_jja[yr].median(), 4) if len(piv_jja) else None for yr in req_years}

        longitudinal.append({
            "det_code": code,
            "label": label,
            "unit": unit,
            "n_paired_sites": int(len(piv)),
            "n_paired_jja_sites": int(len(piv_jja)),
            "panel00_medians": p00_yr_meds,
            "panel00_q25": p00_yr_q25,
            "panel00_q75": p00_yr_q75,
            "panel00_jja_medians": p00_jja_meds,
            "all_sites_medians": all_yr_meds,
            "friedman_chi2": rround(stat_f, 2),
            "friedman_p": float(f"{p_f:.3e}"),
            "median_theil_sen_slope_per_yr": rround(np.median(slopes_arr), 5),
            "pct_sites_increasing": rround(100.0 * float((slopes_arr > 0).mean()), 1),
            "pct_sites_decreasing": rround(100.0 * float((slopes_arr < 0).mean()), 1),
        })

    # Annual summary of all-site WQ records
    all_annual_table = pd.DataFrame([
        {
            "det_code": r["det_code"],
            "label": r["label"],
            "unit": r["unit"],
            "n_paired_p00": r["n_paired_sites"],
            "p00_2021": r["panel00_medians"]["2021"],
            "p00_2022": r["panel00_medians"]["2022"],
            "p00_2023": r["panel00_medians"]["2023"],
            "p00_2024": r["panel00_medians"]["2024"],
            "friedman_chi2": r["friedman_chi2"],
            "friedman_p": r["friedman_p"],
            "pct_increasing": r["pct_sites_increasing"],
        }
        for r in longitudinal
    ])
    all_annual_table.to_csv(TABLES_DIR / "panel00_longitudinal.csv", index=False)

    results["module4_temporal"] = {
        "monthly_regimes": monthly_data,
        "seasonal_regimes": seasonal_data,
        "panel00_longitudinal": longitudinal,
        "note": (
            "Panel_00 paired analysis holds site composition strictly constant across 2021–2024. "
            "With only 4 annual points, results capture inter-annual weather variability (notably the "
            "2022 summer drought/heatwave vs wet 2023–2024) rather than long-term structural trends."
        ),
    }

    # =========================================================================
    # MODULE 5: Emerging Contaminants (LC-MS/GC-MS) & Metal Bioavailability
    # =========================================================================
    print("[M5] Emerging contaminants & metal bioavailability ...")
    n_gcms_sites = qa_audit["screening_denominators"]["gcms_4994_sites"]
    n_gcms_samples = qa_audit["screening_denominators"]["gcms_4994_samples"]
    n_lcms_sites = qa_audit["screening_denominators"]["lcms_7299_sites"]
    n_lcms_samples = qa_audit["screening_denominators"]["lcms_7299_samples"]

    # Class breakdown
    cat_summary = []
    for cat, grp in lcms.groupby("compound_category"):
        cat_summary.append({
            "category": cat,
            "n_detections": int(len(grp)),
            "unique_compounds": int(grp["compound_name"].nunique()),
            "n_sites": int(grp["network_id"].nunique()),
            "pct_of_detections": rround(100.0 * len(grp) / len(lcms), 2),
        })
    cat_summary.sort(key=lambda x: x["n_detections"], reverse=True)

    # Top 25 detected compounds with site detection freq against appropriate screened method denominator
    comp_rows = []
    for (cname, method, cat, in_tdb), grp in lcms.groupby(["compound_name", "screening_method", "compound_category", "in_target_db"]):
        denom_sites = n_gcms_sites if method == "GCMS" else n_lcms_sites
        denom_samp = n_gcms_samples if method == "GCMS" else n_lcms_samples
        n_s = int(grp["network_id"].nunique())
        n_smp = int(grp["sample_id"].nunique())
        vals = grp["meas_result_num"].dropna()
        comp_rows.append({
            "compound": cname,
            "method": method,
            "category": cat,
            "in_target_db": bool(in_tdb),
            "n_detections": int(len(grp)),
            "n_sites": n_s,
            "pct_screened_sites": rround(100.0 * n_s / denom_sites, 1) if denom_sites else None,
            "pct_screened_samples": rround(100.0 * n_smp / denom_samp, 1) if denom_samp else None,
            "median_ug_l": rround(vals.median(), 4) if len(vals) else None,
            "p90_ug_l": rround(vals.quantile(0.90), 4) if len(vals) else None,
        })
    comp_df = pd.DataFrame(comp_rows).sort_values("n_detections", ascending=False)
    comp_df.to_csv(TABLES_DIR / "lcms_gcms_top_compounds.csv", index=False)

    # Chemical cocktail richness per GCMS-screened site (include 0-detection screened sites!)
    gcms_all_sites = set(wq.loc[wq["det_code"] == "4994", "network_id"].unique())
    gcms_only = lcms[lcms["screening_method"] == "GCMS"]
    gcms_rich = gcms_only.groupby("network_id")["compound_name"].nunique().reindex(sorted(gcms_all_sites), fill_value=0)
    rich_bins = [
        ("0", int((gcms_rich == 0).sum())),
        ("1–5", int(((gcms_rich >= 1) & (gcms_rich <= 5)).sum())),
        ("6–15", int(((gcms_rich >= 6) & (gcms_rich <= 15)).sum())),
        ("16–30", int(((gcms_rich >= 16) & (gcms_rich <= 30)).sum())),
        ("31–50", int(((gcms_rich >= 31) & (gcms_rich <= 50)).sum())),
        ("51+", int((gcms_rich >= 51).sum())),
    ]

    # Link richness & sewage tracers to chemistry & ecology
    rich_df = pd.DataFrame({"network_id": gcms_rich.index, "richness": gcms_rich.values}).merge(
        site_all[["network_id", "rbd_name", "med_0180", "med_0111", "med_0172", "med_0117", "whpt_aspt"]],
        on="network_id",
        how="left",
    )
    # Sewage markers: Caffeine, Carbamazepine, DEET
    for tracer, pat in [("caffeine_med", "caffeine"), ("carbamazepine_med", "carbamazepine"), ("deet_med", "toluamide")]:
        t_sub = lcms[lcms["compound_name"].str.lower().str.contains(pat, na=False)]
        t_med = t_sub.groupby("network_id")["meas_result_num"].median()
        rich_df[tracer] = rich_df["network_id"].map(t_med)

    rich_corrs = []
    for col, label in [
        ("med_0180", "Orthophosphate"),
        ("med_0111", "Ammoniacal Nitrogen"),
        ("med_0172", "Chloride"),
        ("med_0117", "Nitrate"),
        ("whpt_aspt", "WHPT ASPT (Ecology)"),
    ]:
        sub_c = rich_df[["richness", col]].dropna()
        r, p = stats.spearmanr(sub_c["richness"], sub_c[col])
        rich_corrs.append({"metric": label, "n": int(len(sub_c)), "rho": rround(r, 3), "p_value": float(f"{p:.3e}")})

    # Scatter data for sewage tracer (Caffeine) vs Orthophosphate
    caff_scatter = rich_df.dropna(subset=["med_0180", "richness"])[
        ["network_id", "rbd_name", "richness", "med_0180", "caffeine_med", "whpt_aspt"]
    ].copy()
    caff_scatter_list = [
        {
            "id": r.network_id,
            "rbd": r.rbd_name,
            "richness": int(r.richness),
            "po4": rround(r.med_0180, 4),
            "caffeine": rround(r.caffeine_med, 4) if pd.notna(r.caffeine_med) else None,
            "whpt": rround(r.whpt_aspt, 2) if pd.notna(r.whpt_aspt) else None,
        }
        for r in caff_scatter.itertuples()
    ]

    # Metal Bioavailability Moderation (Dissolved vs BLM ratio vs DOC / Alkalinity / pH)
    metal_pairs = [
        ("Copper", "6450", "4821"),
        ("Zinc", "3408", "4822"),
        ("Nickel", "3410", "3878"),
        ("Lead", "0052", "3377"),
        ("Manganese", "6458", "4820"),
    ]
    bioavail_summary = []
    for mname, diss_code, blm_code in metal_pairs:
        df_m = pd.DataFrame({
            "diss": site_med_mid.get(diss_code),
            "blm": site_med_mid.get(blm_code),
            "doc": site_med_mid.get("0301"),
            "alk": site_med_mid.get("0162"),
            "ph": site_med_mid.get("0061"),
        }).dropna()
        df_m = df_m[df_m["diss"] > 0]
        df_m["ratio"] = (df_m["blm"] / df_m["diss"]).clip(upper=2.0)
        r_doc, p_doc = stats.spearmanr(df_m["doc"], df_m["ratio"])
        r_alk, p_alk = stats.spearmanr(df_m["alk"], df_m["ratio"])
        r_ph, p_ph = stats.spearmanr(df_m["ph"], df_m["ratio"])
        bioavail_summary.append({
            "metal": mname,
            "n_sites": int(len(df_m)),
            "diss_median_ug_l": rround(df_m["diss"].median(), 3),
            "blm_median_ug_l": rround(df_m["blm"].median(), 3),
            "median_bioavail_ratio": rround(df_m["ratio"].median(), 3),
            "rho_ratio_vs_doc": rround(r_doc, 3),
            "p_doc": float(f"{p_doc:.3e}"),
            "rho_ratio_vs_alk": rround(r_alk, 3),
            "p_alk": float(f"{p_alk:.3e}"),
            "rho_ratio_vs_ph": rround(r_ph, 3),
            "p_ph": float(f"{p_ph:.3e}"),
        })

    results["module5_contaminants"] = {
        "denominators": {
            "gcms_screened_sites": n_gcms_sites,
            "gcms_screened_samples": n_gcms_samples,
            "lcms_screened_sites": n_lcms_sites,
            "lcms_screened_samples": n_lcms_samples,
            "gcms_text_breakdown": qa_audit["screening_denominators"]["gcms_4994_text_breakdown"],
            "total_detection_rows": int(len(lcms)),
            "target_db_match_rate_pct": qa_audit["lcms_gcms"]["target_db_match_rate_pct"],
            "non_target_library_match_rows": int((~lcms["in_target_db"]).sum()),
        },
        "category_breakdown": cat_summary,
        "top_25_compounds": comp_df.head(25).to_dict(orient="records"),
        "cocktail_richness": {
            "n_gcms_screened_sites": int(len(gcms_rich)),
            "min": int(gcms_rich.min()),
            "median": rround(gcms_rich.median(), 1),
            "p90": rround(gcms_rich.quantile(0.90), 1),
            "max": int(gcms_rich.max()),
            "histogram": [{"bin": b, "count": c} for b, c in rich_bins],
            "correlations": rich_corrs,
            "scatter_sites": caff_scatter_list,
        },
        "metal_bioavailability": bioavail_summary,
        "blm_eqs_exceedance": blm_results,
    }

    # =========================================================================
    # MODULE 6: Multivariate Hydrochemical Typology (PCA & K-Means Clustering)
    # =========================================================================
    print("[M6] PCA & K-Means hydrochemical typology ...")
    pca_cols = {
        "med_0061": ("pH", False),
        "med_0077": ("Conductivity", True),
        "med_0162": ("Alkalinity", True),
        "med_0172": ("Chloride", True),
        "med_0301": ("DOC", True),
        "med_0180": ("Orthophosphate", True),
        "med_0117": ("Nitrate", True),
        "med_0111": ("Ammoniacal N", True),
        "med_9901": ("DO (% sat)", False),
        "med_0076": ("Water Temp", False),
    }
    clust_df = site_all[["network_id", "rbd_name", "whpt_aspt", "rmni", "hms_score", "percent_silt"] + list(pca_cols.keys())].dropna(subset=list(pca_cols.keys())).copy()

    X_raw = np.zeros((len(clust_df), len(pca_cols)), dtype=float)
    feat_names = []
    for i, (col, (lbl, use_log)) in enumerate(pca_cols.items()):
        v = clust_df[col].values.astype(float)
        if use_log:
            v = np.log1p(np.maximum(v, 0.0))
        X_raw[:, i] = v
        feat_names.append(lbl)

    scaler = StandardScaler()
    X_scaled = scaler.fit_transform(X_raw)

    pca = PCA(n_components=5, random_state=42)
    scores = pca.fit_transform(X_scaled)
    clust_df["pc1"] = scores[:, 0]
    clust_df["pc2"] = scores[:, 1]
    clust_df["pc3"] = scores[:, 2]

    # Test k in {3, 4, 5, 6}
    sil_scores = []
    km_models = {}
    for k in [3, 4, 5, 6]:
        km = KMeans(n_clusters=k, n_init=25, random_state=42)
        labels = km.fit_predict(X_scaled)
        sil = float(silhouette_score(X_scaled, labels))
        sil_scores.append({"k": k, "silhouette": rround(sil, 4), "inertia": rround(km.inertia_, 1)})
        km_models[k] = (km, labels)

    # Select best interpretable k between 4 and 5 (highest silhouette among k in {4, 5})
    best_k = max([4, 5], key=lambda k: silhouette_score(X_scaled, km_models[k][1]))
    km_best, best_labels = km_models[best_k]
    clust_df["cluster_raw"] = best_labels

    # Inspect centroids to assign objective, data-driven archetype names
    c_stats = []
    for cid in range(best_k):
        g = clust_df[clust_df["cluster_raw"] == cid]
        c_stats.append({
            "raw_id": cid,
            "n": int(len(g)),
            "alk": float(g["med_0162"].median()),
            "cond": float(g["med_0077"].median()),
            "doc": float(g["med_0301"].median()),
            "po4": float(g["med_0180"].median()),
            "no3": float(g["med_0117"].median()),
            "nh4": float(g["med_0111"].median()),
            "do": float(g["med_9901"].median()),
            "ph": float(g["med_0061"].median()),
            "cl": float(g["med_0172"].median()),
            "temp": float(g["med_0076"].median()),
        })

    # Deterministic naming based on distinctive hydrochemical axes
    assigned_names: dict[int, str] = {}
    remaining = list(c_stats)

    # Highest PO4 + NH4 = Urban / Sewage-Stressed Lowland
    urban = max(remaining, key=lambda s: (s["po4"] / 0.1) + (s["nh4"] / 0.1))
    assigned_names[urban["raw_id"]] = "Nutrient & Urban-Stressed"
    remaining.remove(urban)

    # Lowest Alk + lowest Cond = Soft-water Upland (check DOC to label peaty vs clean)
    soft = min(remaining, key=lambda s: s["alk"])
    if soft["doc"] > 4.5:
        assigned_names[soft["raw_id"]] = "Soft-Water Peaty Upland"
    else:
        assigned_names[soft["raw_id"]] = "Clean Soft-Water Upland"
    remaining.remove(soft)

    # If any remaining has notably elevated DOC & low-moderate DO, label DOC-rich / Low-O2
    if len(remaining) >= 2:
        doc_rich = max(remaining, key=lambda s: s["doc"] - 0.05 * s["do"])
        if doc_rich["doc"] >= 5.0 or doc_rich["do"] < 88:
            assigned_names[doc_rich["raw_id"]] = "DOC-Rich / Lowland Fen & Slow"
            remaining.remove(doc_rich)

    # If >=2 remain: distinguish high-NO3 arable vs calcareous lower-nutrient
    if len(remaining) >= 2:
        hi_no3 = max(remaining, key=lambda s: s["no3"])
        assigned_names[hi_no3["raw_id"]] = "Arable Nitrate-Enriched"
        remaining.remove(hi_no3)
    for rem in remaining:
        if rem["alk"] >= 120:
            assigned_names[rem["raw_id"]] = "Calcareous Lowland"
        else:
            assigned_names[rem["raw_id"]] = "Moderate-Alkalinity Mixed"

    # Sort archetypes by WHPT ASPT descending (cleanest to most stressed)
    clust_df["archetype"] = clust_df["cluster_raw"].map(assigned_names)
    arch_order = (
        clust_df.groupby("archetype")["whpt_aspt"].median().sort_values(ascending=False).index.tolist()
    )
    arch_profiles = []
    for aname in arch_order:
        g = clust_df[clust_df["archetype"] == aname]
        rbd_top = g["rbd_name"].value_counts().head(3).to_dict()
        arch_profiles.append({
            "archetype": aname,
            "n_sites": int(len(g)),
            "pct_sites": rround(100.0 * len(g) / len(clust_df), 1),
            "alk_median": rround(g["med_0162"].median(), 1),
            "cond_median": rround(g["med_0077"].median(), 0),
            "doc_median": rround(g["med_0301"].median(), 2),
            "po4_median": rround(g["med_0180"].median(), 4),
            "no3_median": rround(g["med_0117"].median(), 2),
            "nh4_median": rround(g["med_0111"].median(), 4),
            "do_median": rround(g["med_9901"].median(), 1),
            "ph_median": rround(g["med_0061"].median(), 2),
            "cl_median": rround(g["med_0172"].median(), 1),
            "whpt_aspt_median": rround(g["whpt_aspt"].dropna().median(), 2) if g["whpt_aspt"].notna().any() else None,
            "rmni_median": rround(g["rmni"].dropna().median(), 2) if g["rmni"].notna().any() else None,
            "hms_median": rround(g["hms_score"].dropna().median(), 0) if g["hms_score"].notna().any() else None,
            "silt_median": rround(g["percent_silt"].dropna().median(), 1) if g["percent_silt"].notna().any() else None,
            "top_rbds": rbd_top,
        })

    # Attach archetype to site_all for map
    site_all["archetype"] = site_all["network_id"].map(clust_df.set_index("network_id")["archetype"])

    pca_loadings = [
        {
            "feature": feat_names[i],
            "pc1": rround(pca.components_[0, i], 3),
            "pc2": rround(pca.components_[1, i], 3),
            "pc3": rround(pca.components_[2, i], 3),
        }
        for i in range(len(feat_names))
    ]
    pca_points = [
        {
            "id": r.network_id,
            "rbd": r.rbd_name,
            "arch": r.archetype,
            "pc1": rround(r.pc1, 3),
            "pc2": rround(r.pc2, 3),
            "po4": rround(r.med_0180, 4),
            "no3": rround(r.med_0117, 2),
            "whpt": rround(r.whpt_aspt, 2) if pd.notna(r.whpt_aspt) else None,
        }
        for r in clust_df.itertuples()
    ]

    results["module6_typology"] = {
        "n_sites_clustered": int(len(clust_df)),
        "selected_k": int(best_k),
        "silhouette_evaluation": sil_scores,
        "explained_variance_pct": [rround(100.0 * v, 2) for v in pca.explained_variance_ratio_],
        "cumulative_variance_pc1_pc3_pct": rround(100.0 * float(pca.explained_variance_ratio_[:3].sum()), 2),
        "loadings": pca_loadings,
        "archetypes": arch_profiles,
        "pca_points": pca_points,
    }

    # =========================================================================
    # MODULE 7: Integrated Ecosystem Health (Chem x Ecology x Habitat)
    # =========================================================================
    print("[M7] Integrated ecosystem health & predictive modelling ...")
    pressure_vars = [
        ("med_0180", "Orthophosphate"),
        ("med_0117", "Nitrate"),
        ("med_0111", "Ammoniacal N"),
        ("med_9901", "Dissolved O₂ (%)"),
        ("med_0077", "Conductivity"),
        ("med_0162", "Alkalinity"),
        ("med_0301", "DOC"),
        ("med_0172", "Chloride"),
        ("med_4821", "Copper (BLM)"),
        ("med_4822", "Zinc (BLM)"),
        ("hms_score", "Habitat Mod. (HMS)"),
        ("hqa_score", "Habitat Qual. (HQA)"),
        ("percent_silt", "Bed Silt (%)"),
    ]
    bio_vars = [
        ("whpt_aspt", "WHPT ASPT"),
        ("whpt_ntaxa", "WHPT Taxa"),
        ("psi_mixed_level_score", "PSI (Fine Sediment)"),
        ("life_family_index", "LIFE (Flow)"),
        ("rmni", "RMNI (Macrophyte)"),
        ("rfa_pc", "Fil. Algae Cover"),
        ("dia_pct_organic_tolerant", "Diatom Org. Tol. (%)"),
        ("dia_pct_motile", "Diatom Motile (%)"),
    ]

    corr_cells = []
    pvals_raw = []
    for pcol, plbl in pressure_vars:
        for bcol, blbl in bio_vars:
            sub_cb = site_all[[pcol, bcol]].dropna()
            if len(sub_cb) < 30:
                continue
            rho, pv = stats.spearmanr(sub_cb[pcol], sub_cb[bcol])
            corr_cells.append({
                "pressure": plbl,
                "bio": blbl,
                "n": int(len(sub_cb)),
                "rho": rround(rho, 3),
                "p_raw": float(pv),
            })
            pvals_raw.append(float(pv))

    _, qvals, _, _ = multipletests(pvals_raw, method="fdr_bh")
    for cell, qv in zip(corr_cells, qvals):
        cell["q_fdr"] = float(f"{qv:.3e}")
        cell["sig"] = bool(qv < 0.05)
        cell["sig_strong"] = bool(qv < 0.001)
        del cell["p_raw"]

    # 5-fold CV Random Forest & Ridge predicting WHPT ASPT and RMNI
    chem_feats = {
        "med_0180": "Orthophosphate",
        "med_0117": "Nitrate",
        "med_0111": "Ammoniacal N",
        "med_9901": "DO (% sat)",
        "med_0061": "pH",
        "med_0077": "Conductivity",
        "med_0162": "Alkalinity",
        "med_0301": "DOC",
        "med_0172": "Chloride",
        "med_0076": "Water Temp",
    }
    hab_feats = {
        "hms_score": "HMS (Modification)",
        "hqa_score": "HQA (Habitat Quality)",
        "percent_silt": "Bed Silt (%)",
    }

    def run_models(target_col: str, target_label: str) -> dict:
        all_cols = list(chem_feats.keys()) + list(hab_feats.keys())
        mdf = site_all[[target_col] + all_cols].dropna().copy()
        y = mdf[target_col].values.astype(float)
        kf = KFold(n_splits=5, shuffle=True, random_state=42)

        blocks = {
            "Chemistry only": list(chem_feats.keys()),
            "Habitat & Silt only": list(hab_feats.keys()),
            "Combined (Chem + Hab)": all_cols,
        }
        block_res = {}
        comb_rf_imps = []
        for bname, cols in blocks.items():
            X = mdf[cols].values.astype(float)
            # Log-transform positive skewed chemistry columns for linear Ridge
            X_lin = X.copy()
            for idx_c, c in enumerate(cols):
                if c in {"med_0180", "med_0117", "med_0111", "med_0077", "med_0162", "med_0301", "med_0172", "hms_score", "percent_silt"}:
                    X_lin[:, idx_c] = np.log1p(np.maximum(X_lin[:, idx_c], 0.0))

            r2_rf, mae_rf, r2_rg, mae_rg = [], [], [], []
            for tr, te in kf.split(X):
                rf = RandomForestRegressor(n_estimators=200, max_depth=12, min_samples_leaf=4, random_state=42, n_jobs=-1)
                rf.fit(X[tr], y[tr])
                pred_rf = rf.predict(X[te])
                r2_rf.append(r2_score(y[te], pred_rf))
                mae_rf.append(mean_absolute_error(y[te], pred_rf))

                sc = StandardScaler()
                Xtr_s = sc.fit_transform(X_lin[tr])
                Xte_s = sc.transform(X_lin[te])
                rg = Ridge(alpha=10.0)
                rg.fit(Xtr_s, y[tr])
                pred_rg = rg.predict(Xte_s)
                r2_rg.append(r2_score(y[te], pred_rg))
                mae_rg.append(mean_absolute_error(y[te], pred_rg))

            block_res[bname] = {
                "rf_r2": rround(np.mean(r2_rf), 3),
                "rf_r2_sd": rround(np.std(r2_rf), 3),
                "rf_mae": rround(np.mean(mae_rf), 3),
                "ridge_r2": rround(np.mean(r2_rg), 3),
                "ridge_mae": rround(np.mean(mae_rg), 3),
            }

            if bname == "Combined (Chem + Hab)":
                # Fit on 80/20 holdout for unbiased permutation importance
                tr_i, te_i = next(kf.split(X))
                rf_full = RandomForestRegressor(n_estimators=300, max_depth=12, min_samples_leaf=4, random_state=42, n_jobs=-1)
                rf_full.fit(X[tr_i], y[tr_i])
                pi = permutation_importance(rf_full, X[te_i], y[te_i], n_repeats=15, random_state=42, n_jobs=-1)
                all_labels = {**chem_feats, **hab_feats}
                for idx_c, c in enumerate(cols):
                    comb_rf_imps.append({
                        "feature": all_labels[c],
                        "block": "Chemistry" if c in chem_feats else "Habitat & Silt",
                        "importance": rround(float(pi.importances_mean[idx_c]), 4),
                        "std": rround(float(pi.importances_std[idx_c]), 4),
                    })
                comb_rf_imps.sort(key=lambda d: d["importance"], reverse=True)

        return {
            "target": target_label,
            "n_sites": int(len(mdf)),
            "blocks": block_res,
            "permutation_importance": comb_rf_imps,
        }

    model_whpt = run_models("whpt_aspt", "WHPT ASPT (Macroinvertebrates)")
    model_rmni = run_models("rmni", "RMNI (Macrophytes)")

    # Riparian Land Use summary
    lu_rows = []
    for lu, grp in site_all.groupby("primary_land_use_group"):
        if pd.isna(lu) or lu == "Not recorded" or len(grp) < 15:
            continue
        lu_rows.append({
            "land_use": lu,
            "n_sites": int(len(grp)),
            "po4_median": rround(grp["med_0180"].dropna().median(), 4) if grp["med_0180"].notna().any() else None,
            "no3_median": rround(grp["med_0117"].dropna().median(), 2) if grp["med_0117"].notna().any() else None,
            "nh4_median": rround(grp["med_0111"].dropna().median(), 4) if grp["med_0111"].notna().any() else None,
            "silt_median": rround(grp["percent_silt"].dropna().median(), 1) if grp["percent_silt"].notna().any() else None,
            "whpt_aspt_median": rround(grp["whpt_aspt"].dropna().median(), 2) if grp["whpt_aspt"].notna().any() else None,
            "rmni_median": rround(grp["rmni"].dropna().median(), 2) if grp["rmni"].notna().any() else None,
            "hms_median": rround(grp["hms_score"].dropna().median(), 0) if grp["hms_score"].notna().any() else None,
        })
    lu_rows.sort(key=lambda x: x["whpt_aspt_median"] or 0, reverse=True)

    # Invasive riparian species by RBD (RHS sites)
    rhs_sub = site_all[site_all["hms_score"].notna()].copy()
    inv_nat = {
        "n_rhs_sites": int(len(rhs_sub)),
        "balsam_pct": rround(100.0 * float(rhs_sub["balsam_present"].mean()), 1),
        "balsam_sites": int(rhs_sub["balsam_present"].sum()),
        "hogweed_pct": rround(100.0 * float(rhs_sub["hogweed_present"].mean()), 1),
        "hogweed_sites": int(rhs_sub["hogweed_present"].sum()),
        "knotweed_pct": rround(100.0 * float(rhs_sub["knotweed_present"].mean()), 1),
        "knotweed_sites": int(rhs_sub["knotweed_present"].sum()),
    }
    inv_by_rbd = []
    for rbd, grp in rhs_sub.groupby("rbd_name"):
        inv_by_rbd.append({
            "rbd": rbd,
            "n_rhs_sites": int(len(grp)),
            "balsam_pct": rround(100.0 * float(grp["balsam_present"].mean()), 1),
            "hogweed_pct": rround(100.0 * float(grp["hogweed_present"].mean()), 1),
            "knotweed_pct": rround(100.0 * float(grp["knotweed_present"].mean()), 1),
        })
    inv_by_rbd.sort(key=lambda x: x["balsam_pct"], reverse=True)

    results["module7_ecosystem"] = {
        "pressure_labels": [lbl for _, lbl in pressure_vars],
        "bio_labels": [lbl for _, lbl in bio_vars],
        "spearman_matrix": corr_cells,
        "models": {
            "whpt_aspt": model_whpt,
            "rmni": model_rmni,
        },
        "land_use": lu_rows,
        "invasive_species": {
            "national": inv_nat,
            "by_rbd": inv_by_rbd,
        },
    }

    # =========================================================================
    # Compact per-site array for interactive England map (WQ sites + coords)
    # =========================================================================
    map_sites = site_all[site_all["lat"].notna() & site_all["lon"].notna() & site_all["med_0180"].notna()].copy()
    sites_map_list = []
    for r in map_sites.itertuples():
        sites_map_list.append({
            "id": r.network_id,
            "name": str(r.waterbody_name) if pd.notna(r.waterbody_name) else r.network_id,
            "rbd": str(r.rbd_name) if pd.notna(r.rbd_name) else "",
            "mc": str(r.mancat_name) if pd.notna(r.mancat_name) else "",
            "p": str(r.current_panel),
            "lat": round(float(r.lat), 4),
            "lon": round(float(r.lon), 4),
            "po4": rround(r.med_0180, 4),
            "no3": rround(r.med_0117, 2),
            "nh4": rround(r.med_0111, 4),
            "do": rround(r.med_9901, 1),
            "doc": rround(r.med_0301, 2),
            "alk": rround(r.med_0162, 1),
            "sc": int(r.stressor_count) if pd.notna(r.stressor_count) else None,
            "whpt": rround(r.whpt_aspt, 2) if pd.notna(r.whpt_aspt) else None,
            "rmni": rround(r.rmni, 2) if pd.notna(r.rmni) else None,
            "hms": rround(r.hms_score, 0) if pd.notna(r.hms_score) else None,
            "silt": rround(r.percent_silt, 1) if pd.notna(r.percent_silt) else None,
            "rich": int(r.cocktail_richness) if pd.notna(r.cocktail_richness) else None,
            "arch": str(r.archetype) if pd.notna(r.archetype) else None,
        })

    results["module3_spatial"] = {
        "rbd_summary": rbd_df.to_dict(orient="records"),
        "kruskal_wallis": kw_tests,
        "geographic_gradients": grad_rows,
        "mancat_summary": mancat_df.to_dict(orient="records"),
        "sites_map_data": sites_map_list,
    }

    # Save master site export CSV for transparency
    site_all.to_csv(TABLES_DIR / "sites_integrated_analysis.csv", index=False)

    # Save sanitised JSON
    clean_res = clean_json(results)
    out_json = PROC_DIR / "analysis_results.json"
    out_json.write_text(json.dumps(clean_res, allow_nan=False, separators=(",", ":")), encoding="utf-8")
    print(f"[ok] Wrote {out_json} ({out_json.stat().st_size:,} bytes)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
