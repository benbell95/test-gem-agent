"""Step 2: Data QA audit, censoring preparation, and relational table builder.

Reads raw CSVs from data/raw/NCEA_River_Surveillance_Network_ARD_Open/ and writes:
- data/processed/sites_master.csv
- data/processed/wq_clean.parquet / pickle (we use CSV/pickle for zero extra deps)
- data/processed/wq_censoring_audit.csv
- data/processed/ecology_site_summary.csv
- data/processed/lcms_gcms_clean.csv
- data/processed/qa_audit.json
"""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd

ROOT_DIR = Path(__file__).resolve().parents[1]
RAW_DIR = ROOT_DIR / "data" / "raw" / "NCEA_River_Surveillance_Network_ARD_Open"
PROC_DIR = ROOT_DIR / "data" / "processed"
TABLES_DIR = PROC_DIR / "tables"

# Physically plausible ranges for outlier flagging (code -> (min, max, label))
PLAUSIBLE_RANGES: dict[str, tuple[float, float, str]] = {
    "0061": (2.0, 12.0, "pH"),
    "0076": (-2.0, 40.0, "Water Temperature (C)"),
    "9901": (0.0, 250.0, "Dissolved Oxygen (% sat)"),
    "9924": (0.0, 30.0, "Dissolved Oxygen (mg/L)"),
}

SEASON_MAP = {
    12: "Winter (DJF)",
    1: "Winter (DJF)",
    2: "Winter (DJF)",
    3: "Spring (MAM)",
    4: "Spring (MAM)",
    5: "Spring (MAM)",
    6: "Summer (JJA)",
    7: "Summer (JJA)",
    8: "Summer (JJA)",
    9: "Autumn (SON)",
    10: "Autumn (SON)",
    11: "Autumn (SON)",
}


def map_compound_category(compound_use: str, compound_name: str, in_target_db: bool) -> str:
    """Map raw Target Database compound_use_1 (or name) to clean parent class."""
    u = str(compound_use or "").strip().lower()
    n = str(compound_name or "").strip().lower()

    if u:
        if any(k in u for k in ["pah", "poly aromatic hydrocarbon"]):
            return "PAHs"
        if any(k in u for k in ["pesticide", "herbicide", "fungicide", "insecticide", "plant growth"]):
            return "Pesticides & Herbicides"
        if any(k in u for k in ["veterinary", "equine", "antibiotic", "anti-inflammatory", "pharmaceutical", "drug", "analgesic", "anticonvulsant", "antidepressant", "beta-blocker", "antihistamine", "diuretic", "hormone", "steroid", "stimulant", "opioid", "ssri"]):
            return "Pharmaceuticals & Veterinary"
        if any(k in u for k in ["personal-care", "fragrance", "cosmetic", "allergen", "uv filter", "sunscreen", "insect repellent", "lifestyle", "food additive", "sweetener"]):
            return "Sewage, Lifestyle & Personal Care"
        if any(k in u for k in ["flame retardant", "plasticizer", "plasticiser", "phthalate"]):
            return "Flame Retardants & Plasticisers"
        if any(k in u for k in ["solvent", "intermediate", "surfactant", "rubber", "dye", "industrial", "antioxidant", "corrosion", "biocide", "fuel", "additive", "resin", "monomer"]):
            return "Industrial, Solvents & Surfactants"

    # Known frequent matches by compound name (including unmatched library matches)
    if any(k in n for k in ["fluoranthene", "pyrene", "chrysene", "benz[a]anthracene", "naphthalene", "phenanthrene", "anthracene"]):
        return "PAHs"
    if any(k in n for k in ["phosphate", "phthalate", "terephthalic", "bis(2-ethylhexyl)", "tribromophenol"]):
        return "Flame Retardants & Plasticisers"
    if any(k in n for k in ["caffeine", "nicotine", "cotinine", "toluamide", "deet", "crotamiton", "cyclopenta[g]-2-benzopyran", "galaxolide", "tetraacetylethylenediamine", "taed", "benzophenone", "sucralose", "menthol"]):
        return "Sewage, Lifestyle & Personal Care"
    if any(k in n for k in ["carbamazepine", "diclofenac", "ibuprofen", "paracetamol", "atenolol", "metformin", "tramadol", "venlafaxine", "gabapentin", "lidocaine", "sulfamethoxazole", "trimethoprim"]):
        return "Pharmaceuticals & Veterinary"
    if any(k in n for k in ["benzothiazole", "diphenyl sulfone", "dimethyl sulfone", "ethanone", "tetramethyl-5-decyne", "inden-4-one", "inden-5-one"]):
        return "Industrial, Solvents & Surfactants"

    return "Other / Unclassified" if in_target_db else "Other (Non-target match)"


def simplify_land_use(raw: str) -> str:
    """Group multi-label BIOSYS primary_land_use into clean analytical classes."""
    s = str(raw or "").strip().upper()
    if not s:
        return "Not recorded"
    # Take first primary descriptor before semicolon
    first = s.split(";")[0]
    if "TILLED LAND" in first or "ARABLE" in first:
        return "Arable (Tilled Land)"
    if "IMPROVED PASTURE" in first:
        return "Improved Pasture"
    if "ROUGH/UNIMPROVED" in first:
        return "Unimproved Pasture"
    if "BROADLEAF" in first or "MIXED WOODLAND" in first:
        return "Broadleaf / Mixed Woodland"
    if "CONIFEROUS" in first:
        return "Coniferous Woodland"
    if "MOORLAND" in first or "HEATH" in first or "BOG" in first or "PEAT" in first:
        return "Moorland / Heath / Bog"
    if "SUBURBAN" in first or "URBAN" in first or "INDUSTRIAL" in first or "ROAD" in first:
        return "Urban / Suburban / Industrial"
    if "PARKLAND" in first or "GARDEN" in first or "AMENITY" in first:
        return "Parkland & Gardens"
    if "TALL HERBS" in first or "SCRUB" in first:
        return "Tall Herbs & Scrub"
    return "Other"


def main() -> int:
    PROC_DIR.mkdir(parents=True, exist_ok=True)
    TABLES_DIR.mkdir(parents=True, exist_ok=True)
    qa: dict = {}

    # 1. Sites & Catchments master table
    print("[1/4] Building sites_master.csv ...")
    sites = pd.read_csv(RAW_DIR / "RSN Sites.csv", low_memory=False)
    catch = pd.read_csv(RAW_DIR / "RSN Site Catchments.csv", low_memory=False)
    wq_pts = pd.read_csv(RAW_DIR / "RSN Water Quality Sample Points.csv", low_memory=False)
    eco_pts = pd.read_csv(RAW_DIR / "RSN Ecology Sample Points.csv", low_memory=False)
    panel_design = pd.read_csv(RAW_DIR / "RSN Panel Design.csv", low_memory=False)

    wq_dup_ids = wq_pts[wq_pts.duplicated("network_id", keep=False)]["network_id"].unique().tolist()
    eco_dup_ids = eco_pts[eco_pts.duplicated("network_id", keep=False)]["network_id"].unique().tolist()

    wq_pts_current = wq_pts.sort_values("sample_point_status", ascending=True).drop_duplicates("network_id", keep="first")
    sites_master = sites.merge(
        catch.drop(columns=["ea_area_name_pf", "ea_area_name_wm", "waterbody_id", "waterbody_cat"], errors="ignore"),
        on="network_id",
        how="left",
    )
    sites_master = sites_master.merge(
        wq_pts_current[["network_id", "wgs84_lat", "wgs84_long", "sample_point_status"]].rename(
            columns={"wgs84_lat": "wq_lat", "wgs84_long": "wq_lon", "sample_point_status": "wq_point_status"}
        ),
        on="network_id",
        how="left",
    )
    # Prefer GRTS coordinates if present, else WQ point coordinates
    sites_master["lat"] = sites_master["grts_wgs84_lat"].fillna(sites_master["wq_lat"])
    sites_master["lon"] = sites_master["grts_wgs84_long"].fillna(sites_master["wq_lon"])

    sites_master.to_csv(PROC_DIR / "sites_master.csv", index=False)
    qa["sites"] = {
        "n_sites": int(len(sites_master)),
        "n_catchments": int(len(catch)),
        "panel_counts": sites_master["current_panel"].value_counts().sort_index().to_dict(),
        "status_counts": sites_master["site_status"].value_counts().to_dict(),
        "rbd_counts": sites_master["rbd_name"].value_counts().to_dict(),
        "wq_sample_points_rows": int(len(wq_pts)),
        "wq_sample_points_dup_network_ids": wq_dup_ids,
        "wq_sample_points_note": (
            f"RSN Water Quality Sample Points has {len(wq_pts)} rows for {wq_pts['network_id'].nunique()} "
            f"unique sites: {', '.join(wq_dup_ids)} has both a Superseded and Current row."
        ),
        "eco_sample_points_rows": int(len(eco_pts)),
        "eco_sample_points_dup_network_ids": eco_dup_ids,
        "panel_design_rows": int(len(panel_design)),
    }
    print(f"      sites_master: {len(sites_master)} rows, {sites_master['rbd_name'].nunique()} RBDs")

    # 2. Water Quality Samples QA & Censoring Audit
    print("[2/4] Cleaning Water Quality Samples (738k rows) ...")
    wq = pd.read_csv(
        RAW_DIR / "RSN Water Quality Samples.csv",
        dtype={"det_code": str, "network_id": str, "wims_id": str, "sample_id": str, "meas_sign": str, "purpose_code": str},
        low_memory=False,
    )
    wq["det_code"] = wq["det_code"].str.strip().str.zfill(4)
    wq["meas_sign"] = wq["meas_sign"].fillna("").str.strip()
    wq["sample_datetime"] = pd.to_datetime(wq["sample_datetime"], errors="coerce")
    wq["year"] = wq["sample_datetime"].dt.year
    wq["month"] = wq["sample_datetime"].dt.month
    wq["season"] = wq["month"].map(SEASON_MAP)

    # Separate numeric vs text determinands
    wq["meas_num"] = pd.to_numeric(wq["meas_result"], errors="coerce")
    is_numeric = wq["meas_num"].notna()
    is_text = ~is_numeric

    # Screening text records (det 4994 = GCMS screen, det 7299 = LCMS screen)
    screen_4994 = wq[wq["det_code"] == "4994"]
    screen_7299 = wq[wq["det_code"] == "7299"]
    qa["screening_denominators"] = {
        "gcms_4994_samples": int(screen_4994["sample_id"].nunique()),
        "gcms_4994_sites": int(screen_4994["network_id"].nunique()),
        "gcms_4994_text_breakdown": screen_4994["text_result"].value_counts().to_dict(),
        "lcms_7299_samples": int(screen_7299["sample_id"].nunique()),
        "lcms_7299_sites": int(screen_7299["network_id"].nunique()),
        "lcms_7299_text_breakdown": screen_7299["text_result"].value_counts().to_dict(),
    }

    purpose_counts = wq["purpose_code"].value_counts(dropna=False).to_dict()
    sign_counts = wq["meas_sign"].value_counts(dropna=False).to_dict()
    date_min = str(wq["sample_datetime"].min())
    date_max = str(wq["sample_datetime"].max())

    wq_num = wq[is_numeric].copy()

    # Flag physically implausible values & negative chemical concentrations
    wq_num["outlier_flag"] = False
    outlier_summary: dict[str, int] = {}
    for code, (lo, hi, label) in PLAUSIBLE_RANGES.items():
        mask = (wq_num["det_code"] == code) & ((wq_num["meas_num"] < lo) | (wq_num["meas_num"] > hi))
        cnt = int(mask.sum())
        if cnt > 0:
            outlier_summary[f"{code}_{label}"] = cnt
            wq_num.loc[mask, "outlier_flag"] = True

    neg_mask = (wq_num["det_code"] != "0076") & (wq_num["meas_num"] < 0)
    neg_cnt = int(neg_mask.sum())
    if neg_cnt > 0:
        outlier_summary["negative_non_temp_concentrations"] = neg_cnt
        wq_num.loc[neg_mask, "outlier_flag"] = True

    # Left-censored substitution bounds (never drop '<' values)
    is_lt = wq_num["meas_sign"] == "<"
    wq_num["is_censored"] = is_lt
    wq_num["val_mid"] = np.where(is_lt, 0.5 * wq_num["meas_num"], wq_num["meas_num"])
    wq_num["val_low"] = np.where(is_lt, 0.0, wq_num["meas_num"])
    wq_num["val_high"] = wq_num["meas_num"]

    # Exclude flagged impossible values from cleaned analytical table (keep audit count)
    n_outliers_excluded = int(wq_num["outlier_flag"].sum())
    wq_clean = wq_num[~wq_num["outlier_flag"]].copy()

    # Censoring & LOD shift audit per determinand per year
    censor_rows = []
    for (det_code, det_desc, unit), grp in wq_clean.groupby(["det_code", "det_desc", "unit_short_desc"]):
        lt_grp = grp[grp["is_censored"]]
        rec = {
            "det_code": det_code,
            "det_desc": det_desc,
            "unit": unit,
            "n_records": int(len(grp)),
            "n_sites": int(grp["network_id"].nunique()),
            "n_censored": int(len(lt_grp)),
            "pct_censored": round(100.0 * len(lt_grp) / len(grp), 2),
            "median_lod": float(lt_grp["meas_num"].median()) if len(lt_grp) else np.nan,
            "min_lod": float(lt_grp["meas_num"].min()) if len(lt_grp) else np.nan,
            "max_lod": float(lt_grp["meas_num"].max()) if len(lt_grp) else np.nan,
        }
        for yr in [2021, 2022, 2023, 2024]:
            yg = grp[grp["year"] == yr]
            ylt = yg[yg["is_censored"]]
            rec[f"pct_lt_{yr}"] = round(100.0 * len(ylt) / len(yg), 2) if len(yg) else np.nan
            rec[f"med_lod_{yr}"] = float(ylt["meas_num"].median()) if len(ylt) else np.nan
        # Detect substantial LOD shift across years (ratio max/min median LOD >= 1.5)
        lods_yr = [rec[f"med_lod_{yr}"] for yr in [2021, 2022, 2023, 2024] if pd.notna(rec[f"med_lod_{yr}"]) and rec[f"med_lod_{yr}"] > 0]
        rec["lod_shift_ratio"] = round(max(lods_yr) / min(lods_yr), 2) if len(lods_yr) >= 2 else 1.0
        rec["lod_shift_flag"] = bool(rec["lod_shift_ratio"] >= 1.5)
        censor_rows.append(rec)

    censor_df = pd.DataFrame(censor_rows).sort_values("n_records", ascending=False)
    censor_df.to_csv(PROC_DIR / "wq_censoring_audit.csv", index=False)
    censor_df.to_csv(TABLES_DIR / "wq_censoring_audit.csv", index=False)

    # Save cleaned numeric WQ as pickle for fast loading by step 3
    keep_cols = [
        "network_id", "sample_id", "sample_datetime", "year", "month", "season",
        "purpose_code", "det_code", "det_desc", "unit_short_desc",
        "meas_sign", "meas_num", "is_censored", "val_mid", "val_low", "val_high",
    ]
    wq_clean[keep_cols].to_pickle(PROC_DIR / "wq_clean.pkl")

    qa["water_quality"] = {
        "raw_rows": int(len(wq)),
        "numeric_rows": int(is_numeric.sum()),
        "text_rows": int(is_text.sum()),
        "clean_numeric_rows": int(len(wq_clean)),
        "unique_samples": int(wq["sample_id"].nunique()),
        "unique_sites_wq": int(wq["network_id"].nunique()),
        "unique_determinands": int(wq["det_code"].nunique()),
        "date_range": [date_min, date_max],
        "purpose_counts": purpose_counts,
        "meas_sign_counts": sign_counts,
        "pct_censored_all_numeric": round(100.0 * float(wq_clean["is_censored"].mean()), 2),
        "outliers_flagged_and_excluded": n_outliers_excluded,
        "outlier_breakdown": outlier_summary,
        "rows_by_year": wq_clean["year"].value_counts().sort_index().to_dict(),
        "samples_by_year": wq_clean.groupby("year")["sample_id"].nunique().to_dict(),
        "determinands_with_lod_shift_flag": int(censor_df["lod_shift_flag"].sum()),
    }
    print(f"      wq_clean: {len(wq_clean):,} rows, {n_outliers_excluded} outliers excluded, {qa['water_quality']['pct_censored_all_numeric']}% censored")

    # 3. Ecology & Habitat QA and Site-level Aggregation
    print("[3/4] Cleaning Ecology & Habitat tables ...")
    inv = pd.read_csv(RAW_DIR / "RSN Macroinvertebrate Samples.csv", low_memory=False)
    mac = pd.read_csv(RAW_DIR / "RSN Macrophyte Samples.csv", low_memory=False)
    dia = pd.read_csv(RAW_DIR / "RSN Diatom Samples.csv", low_memory=False)
    rhs = pd.read_csv(RAW_DIR / "RSN River Habitat Surveys.csv", low_memory=False)

    # Macroinvertebrates: separate bio surveys (whpt_aspt not null) from env-only
    inv_review_flagged = int((inv["review_flag"] == "Yes").sum())
    inv_env_only = int(inv["whpt_aspt"].isna().sum())
    inv_bio_valid = inv[(inv["whpt_aspt"].notna()) & (inv["review_flag"] != "Yes")].copy()
    inv_env_valid = inv[inv["review_flag"] != "Yes"].copy()
    inv_env_valid["land_use_group"] = inv_env_valid["primary_land_use"].map(simplify_land_use)

    inv_site_bio = inv_bio_valid.groupby("network_id").agg(
        n_inv_surveys=("sample_id", "nunique"),
        whpt_aspt=("whpt_aspt", "median"),
        whpt_ntaxa=("whpt_ntaxa", "median"),
        bmwp_aspt=("bmwp_aspt", "median"),
        life_family_index=("life_family_index", "median"),
        psi_mixed_level_score=("psi_mixed_level_score", "median"),
        epsi_mixed_level_score=("epsi_mixed_level_score", "median"),
        cci=("cci", "median"),
    ).reset_index()

    def modal_land_use(s: pd.Series) -> str:
        s2 = s[s != "Not recorded"]
        if len(s2) == 0:
            return "Not recorded"
        return str(s2.value_counts().index[0])

    inv_site_env = inv_env_valid.groupby("network_id").agg(
        percent_silt=("percent_silt", "median"),
        percent_fil_algae=("percent_fil_algae", "median"),
        primary_land_use_group=("land_use_group", modal_land_use),
    ).reset_index()

    # Macrophytes
    mac_review_flagged = int((mac["review_flag"] == "Yes").sum())
    mac_valid = mac[(mac["rmni"].notna()) & (mac["review_flag"] != "Yes")].copy()
    mac_site = mac_valid.groupby("network_id").agg(
        n_mac_surveys=("sample_id", "nunique"),
        rmni=("rmni", "median"),
        rfa_pc=("rfa_pc", "median"),
        rn_a_taxa=("rn_a_taxa", "median"),
        n_rfg=("n_rfg", "median"),
    ).reset_index()

    # Diatoms
    dia_review_flagged = int((dia["review_flag"] == "Yes").sum())
    dia_valid = dia[dia["review_flag"] != "Yes"].copy()
    dia_site = dia_valid.groupby("network_id").agg(
        n_dia_surveys=("sample_id", "nunique"),
        dia_pct_organic_tolerant=("percent_organic_tolerant", "median"),
        dia_pct_motile=("percent_motile", "median"),
        dia_pct_planktonic=("percent_planktonic", "median"),
        dia_pct_saline=("percent_saline", "median"),
    ).reset_index()

    # RHS Habitat & Invasives
    def present_flag(df_col: pd.Series) -> pd.Series:
        return df_col.fillna("NONE").astype(str).str.upper().isin(["PRESENT", "EXTENSIVE"])

    rhs["balsam_present"] = present_flag(rhs["balsam_bankface"]) | present_flag(rhs["balsam_banktop"])
    rhs["hogweed_present"] = present_flag(rhs["hogweed_bankface"]) | present_flag(rhs["hogweed_banktop"])
    rhs["knotweed_present"] = present_flag(rhs["knotweed_bankface"]) | present_flag(rhs["knotweed_banktop"])
    rhs_site = rhs.groupby("network_id").agg(
        n_rhs_surveys=("survey_id", "nunique"),
        hqa_score=("hqa_score", "median"),
        hqa_score_adjusted=("hqa_score_adjusted", "median"),
        hms_score=("hms_score", "median"),
        hms_class=("hms_class", "median"),
        balsam_present=("balsam_present", "max"),
        hogweed_present=("hogweed_present", "max"),
        knotweed_present=("knotweed_present", "max"),
    ).reset_index()

    eco_site = (
        sites_master[["network_id"]]
        .merge(inv_site_bio, on="network_id", how="left")
        .merge(inv_site_env, on="network_id", how="left")
        .merge(mac_site, on="network_id", how="left")
        .merge(dia_site, on="network_id", how="left")
        .merge(rhs_site, on="network_id", how="left")
    )
    eco_site.to_csv(PROC_DIR / "ecology_site_summary.csv", index=False)

    qa["ecology_and_habitat"] = {
        "macroinvertebrates": {
            "raw_rows": int(len(inv)),
            "env_only_rows": inv_env_only,
            "review_flag_yes_excluded": inv_review_flagged,
            "valid_bio_rows": int(len(inv_bio_valid)),
            "valid_bio_sites": int(len(inv_site_bio)),
            "env_sites_with_silt": int(inv_site_env["percent_silt"].notna().sum()),
        },
        "macrophytes": {
            "raw_rows": int(len(mac)),
            "review_flag_yes_excluded": mac_review_flagged,
            "valid_rows": int(len(mac_valid)),
            "valid_sites": int(len(mac_site)),
        },
        "diatoms": {
            "raw_rows": int(len(dia)),
            "review_flag_yes_excluded": dia_review_flagged,
            "valid_rows": int(len(dia_valid)),
            "valid_sites": int(len(dia_site)),
        },
        "river_habitat_survey": {
            "raw_rows": int(len(rhs)),
            "unique_sites": int(len(rhs_site)),
            "completeness_counts": rhs["completeness_band"].value_counts().to_dict(),
            "status_counts": rhs["survey_status"].value_counts().to_dict(),
            "balsam_sites": int(rhs_site["balsam_present"].sum()),
            "hogweed_sites": int(rhs_site["hogweed_present"].sum()),
            "knotweed_sites": int(rhs_site["knotweed_present"].sum()),
        },
    }
    print(f"      ecology_site_summary: inv_bio={len(inv_site_bio)}, mac={len(mac_site)}, dia={len(dia_site)}, rhs={len(rhs_site)}")

    # 4. LC-MS / GC-MS Organic Screening Preparation
    print("[4/4] Joining LC-MS/GC-MS detections to Target Database ...")
    lcms_s = pd.read_csv(RAW_DIR / "RSN LCMS GCMS Samples.csv", low_memory=False)
    lcms_t = pd.read_csv(RAW_DIR / "RSN LCMS GCMS Target Database.csv", low_memory=False)

    lcms_s["method_key"] = lcms_s["method_number_name"].astype(str).str.strip()
    lcms_s["cas_key"] = lcms_s["cas_number"].astype(str).str.strip()
    lcms_s["name_key"] = lcms_s["compound_name"].astype(str).str.strip().str.lower()

    lcms_t["method_key"] = lcms_t["method_number_name"].astype(str).str.strip()
    lcms_t["cas_key"] = lcms_t["cas_number"].astype(str).str.strip()
    lcms_t["name_key"] = lcms_t["compound_name"].astype(str).str.strip().str.lower()

    t_dedup = lcms_t.drop_duplicates(["method_key", "cas_key"])[
        ["method_key", "cas_key", "compound_use_1", "compound_use_2"]
    ]
    joined = lcms_s.merge(t_dedup, on=["method_key", "cas_key"], how="left")
    joined["in_target_db"] = joined["compound_use_1"].notna() | joined.index.isin(
        joined.merge(
            lcms_t.drop_duplicates(["method_key", "cas_key"])[["method_key", "cas_key"]].assign(_m=1),
            on=["method_key", "cas_key"],
            how="left",
        ).query("_m == 1").index
    )

    # Secondary fallback match on name_key only for unmatched
    unm_mask = ~joined["in_target_db"]
    if unm_mask.any():
        t_name = lcms_t.drop_duplicates("name_key").set_index("name_key")["compound_use_1"].to_dict()
        joined.loc[unm_mask, "compound_use_1"] = joined.loc[unm_mask, "name_key"].map(t_name)

    joined["compound_category"] = [
        map_compound_category(u, n, bool(flag))
        for u, n, flag in zip(joined["compound_use_1"], joined["compound_name"], joined["in_target_db"])
    ]
    joined["meas_result_num"] = pd.to_numeric(joined["meas_result"], errors="coerce")
    joined = joined.drop(columns=["method_key", "cas_key", "name_key"])
    joined.to_csv(PROC_DIR / "lcms_gcms_clean.csv", index=False)

    match_rate = round(100.0 * float(joined["in_target_db"].mean()), 2)
    qa["lcms_gcms"] = {
        "total_detection_rows": int(len(joined)),
        "target_db_rows": int(len(lcms_t)),
        "target_db_match_rate_pct": match_rate,
        "less_than_flag_counts": joined["less_than_flag"].value_counts().to_dict(),
        "by_method": {
            m: {
                "rows": int((joined["screening_method"] == m).sum()),
                "sites_with_detections": int(joined.loc[joined["screening_method"] == m, "network_id"].nunique()),
                "samples_with_detections": int(joined.loc[joined["screening_method"] == m, "sample_id"].nunique()),
                "unique_compounds": int(joined.loc[joined["screening_method"] == m, "compound_name"].nunique()),
            }
            for m in ["GCMS", "LCMS"]
        },
        "category_row_counts": joined["compound_category"].value_counts().to_dict(),
    }
    print(f"      lcms_gcms_clean: {len(joined):,} rows, target DB match={match_rate}%")

    # Save QA audit JSON
    qa_path = PROC_DIR / "qa_audit.json"
    qa_path.write_text(json.dumps(qa, indent=2, default=str), encoding="utf-8")
    print(f"[ok] Wrote {qa_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
