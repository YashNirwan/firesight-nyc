"""
FireSight NYC -- Data Pipeline
Pulls NYC Open Data, joins on BBL, computes fire-risk scores.
Scope: Bronx only, 2019-2022 (pre-fire for Twin Parks validation).
"""

from __future__ import annotations

import os
import time
import requests
import pandas as pd
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor, as_completed

RAW_DIR = Path("raw")
OUT_DIR = Path("output")
RAW_DIR.mkdir(exist_ok=True)
OUT_DIR.mkdir(exist_ok=True)

SOCRATA_BASE = "https://data.cityofnewyork.us/resource"
APP_TOKEN = os.environ.get("SOCRATA_APP_TOKEN", "")  # optional but avoids throttling

# Twin Parks BBL (333 E 181st St, Bronx) -- Borough 2, verify block/lot via PLUTO
TWIN_PARKS_ADDRESS = "333 EAST 181 STREET"
TWIN_PARKS_BBL = None  # resolved at runtime from PLUTO

CHUNK = 50_000


def socrata_pull(dataset_id: str, where: str, columns: list[str] | None = None) -> pd.DataFrame:
    """Pull entire filtered dataset from Socrata via $limit/$offset pagination."""
    url = f"{SOCRATA_BASE}/{dataset_id}.json"
    headers = {"X-App-Token": APP_TOKEN} if APP_TOKEN else {}
    frames = []
    offset = 0
    select = ",".join(columns) if columns else "*"
    while True:
        params = {
            "$where": where,
            "$select": select,
            "$limit": CHUNK,
            "$offset": offset,
            "$order": ":id",
        }
        for attempt in range(3):
            try:
                r = requests.get(url, params=params, headers=headers, timeout=60)
                r.raise_for_status()
                batch = r.json()
                break
            except Exception as e:
                if attempt == 2:
                    raise
                print(f"  retry {attempt+1} for {dataset_id} offset {offset}: {e}")
                time.sleep(2 ** attempt)
        if not batch:
            break
        frames.append(pd.DataFrame(batch))
        print(f"  {dataset_id}: fetched {offset + len(batch):,} rows")
        if len(batch) < CHUNK:
            break
        offset += CHUNK
    return pd.concat(frames, ignore_index=True) if frames else pd.DataFrame()


# ---------------------------------------------------------------------------
# Individual dataset pullers
# ---------------------------------------------------------------------------

def pull_311() -> pd.DataFrame:
    cache = RAW_DIR / "311_raw.parquet"
    if cache.exists():
        print("311: using cache")
        return pd.read_parquet(cache)
    print("Pulling 311 complaints...")
    df = socrata_pull(
        "erm2-nwe9",
        where=(
            "borough='BRONX' "
            "AND complaint_type IN('HEAT/HOT WATER','HEATING','ELECTRIC') "
            "AND created_date >= '2019-01-01T00:00:00' "
            "AND created_date < '2022-01-09T00:00:00'"
        ),
        columns=["unique_key", "created_date", "bbl", "incident_address",
                 "complaint_type", "status"],
    )
    df.to_parquet(cache, index=False)
    return df


def pull_hpd() -> pd.DataFrame:
    cache = RAW_DIR / "hpd_raw.parquet"
    if cache.exists():
        print("HPD: using cache")
        return pd.read_parquet(cache)
    print("Pulling HPD violations...")
    # 'class' is the actual HPD column; select it quoted as 'class' in $select
    df = socrata_pull(
        "wvxf-dwi5",
        where=(
            "boroid='2' "
            "AND class='C' "
            "AND inspectiondate >= '2017-01-01T00:00:00' "
            "AND inspectiondate < '2022-01-09T00:00:00'"
        ),
        columns=["violationid", "inspectiondate", "currentstatusdate", "novdescription",
                 "boroid", "block", "lot", "housenumber", "streetname",
                 "currentstatus", "violationstatus"],
    )
    df.to_parquet(cache, index=False)
    return df


def pull_hpd_doors() -> pd.DataFrame:
    """Self-closing door violations are mostly Class B -- pull them separately
    across all classes by description match."""
    cache = RAW_DIR / "hpd_doors_raw.parquet"
    if cache.exists():
        print("HPD doors: using cache")
        return pd.read_parquet(cache)
    print("Pulling HPD self-closing door violations (all classes)...")
    df = socrata_pull(
        "wvxf-dwi5",
        where=(
            "boroid='2' "
            "AND upper(novdescription) LIKE '%SELF-CLOS%' "
            "AND inspectiondate >= '2017-01-01T00:00:00' "
            "AND inspectiondate < '2022-01-09T00:00:00'"
        ),
        columns=["violationid", "inspectiondate", "novdescription",
                 "boroid", "block", "lot", "violationstatus"],
    )
    df.to_parquet(cache, index=False)
    return df


def pull_dob_complaints() -> pd.DataFrame:
    cache = RAW_DIR / "dob_complaints_raw.parquet"
    if cache.exists():
        print("DOB complaints: using cache")
        return pd.read_parquet(cache)
    print("Pulling DOB complaints...")
    df = socrata_pull(
        "eabe-havv",
        where=(
            "date_entered >= '2017-01-01T00:00:00' "
            "AND date_entered < '2022-01-09T00:00:00' "
            "AND community_board >= '200' AND community_board < '300'"
        ),
        columns=["complaint_number", "date_entered", "complaint_category",
                 "status", "bin", "community_board", "house_number", "house_street"],
    )
    df.to_parquet(cache, index=False)
    return df


def pull_dob_violations() -> pd.DataFrame:
    cache = RAW_DIR / "dob_violations_raw.parquet"
    if cache.exists():
        print("DOB violations: using cache")
        return pd.read_parquet(cache)
    print("Pulling DOB violations...")
    df = socrata_pull(
        "3h2n-5cm9",
        where=(
            "boro='2' "
            "AND issue_date >= '2017-01-01T00:00:00'"
            "AND issue_date <  '2022-01-09T00:00:00'"
        ),
        columns=["isn_dob_bis_viol", "issue_date", "violation_type",
                 "violation_category", "description", "boro", "block", "lot", "bin"],
    )
    df.to_parquet(cache, index=False)
    return df


def pull_pluto() -> pd.DataFrame:
    cache = RAW_DIR / "pluto_raw.parquet"
    if cache.exists():
        print("PLUTO: using cache")
        return pd.read_parquet(cache)
    print("Pulling PLUTO (Bronx)...")
    df = socrata_pull(
        "64uk-42ks",
        where="borough='BX'",
        columns=["bbl", "address", "yearbuilt", "numfloors", "unitsres",
                 "bldgclass", "ownername", "latitude", "longitude",
                 "borocode", "block", "lot", "landuse", "assesstot"],
    )
    df.to_parquet(cache, index=False)
    return df


# ---------------------------------------------------------------------------
# BBL helpers
# ---------------------------------------------------------------------------

def normalize_bbl(series: pd.Series) -> pd.Series:
    """Coerce BBL to zero-padded 10-char string: B(1) + Block(5) + Lot(4).

    Handles float-formatted strings like '2031430036.00000000' from PLUTO.
    """
    return (
        series.astype(str)
        .str.strip()
        .str.split(".").str[0]   # drop float decimals
        .str.zfill(10)
    )


def make_bbl(boro: pd.Series, block: pd.Series, lot: pd.Series) -> pd.Series:
    return (
        boro.astype(str).str.strip().str.zfill(1)
        + block.astype(str).str.strip().str.zfill(5)
        + lot.astype(str).str.strip().str.zfill(4)
    )


# ---------------------------------------------------------------------------
# Building-level aggregation
# ---------------------------------------------------------------------------

def aggregate_311(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    df["bbl"] = normalize_bbl(df["bbl"])
    df["created_date"] = pd.to_datetime(df["created_date"], errors="coerce")
    # heat complaints per unit -- we'll divide later after PLUTO join
    agg = (
        df.groupby("bbl")
        .agg(
            heat_complaint_count=("unique_key", "count"),
            heat_complaint_last=("created_date", "max"),
        )
        .reset_index()
    )
    return agg


def aggregate_hpd(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    df["bbl"] = make_bbl(df["boroid"], df["block"], df["lot"])
    df["is_open"] = df["violationstatus"].str.upper().str.contains("OPEN|ACTIVE", na=False)
    df["inspectiondate"] = pd.to_datetime(df["inspectiondate"], errors="coerce")

    agg = (
        df.groupby("bbl")
        .agg(
            hpd_class_c_total=("violationid", "count"),
            hpd_class_c_open=("is_open", "sum"),
            hpd_last_violation_date=("inspectiondate", "max"),
        )
        .reset_index()
    )
    return agg


def aggregate_hpd_doors(df: pd.DataFrame) -> pd.DataFrame:
    """Door violations pulled separately across all classes."""
    df = df.copy()
    df["bbl"] = make_bbl(df["boroid"], df["block"], df["lot"])
    df["is_open"] = df["violationstatus"].str.upper().str.contains("OPEN|ACTIVE", na=False)
    agg = (
        df.groupby("bbl")
        .agg(
            hpd_door_violations=("violationid", "count"),
            hpd_door_open=("is_open", "sum"),
        )
        .reset_index()
    )
    return agg


def aggregate_dob(complaints: pd.DataFrame, violations: pd.DataFrame) -> pd.DataFrame:
    empty = pd.DataFrame(columns=["bbl", "dob_complaints_total",
                                   "dob_fire_complaints", "dob_violations_total"])

    # DOB complaints don't have block/lot -- aggregate by BIN only (no BBL join possible)
    if not complaints.empty:
        c = complaints.copy()
        fire_keywords = "FIRE|SMOKE|SPRINKLER|EGRESS|EXIT"
        c["is_fire_related"] = c["complaint_category"].str.upper().str.contains(fire_keywords, na=False)
        # aggregate by BIN; we'll join to PLUTO via BIN separately if needed
        c_agg = (
            c.groupby("bin")
            .agg(
                dob_complaints_total=("complaint_number", "count"),
                dob_fire_complaints=("is_fire_related", "sum"),
            )
            .reset_index()
            .rename(columns={"bin": "dob_bin"})
        )
    else:
        c_agg = pd.DataFrame(columns=["dob_bin", "dob_complaints_total", "dob_fire_complaints"])

    if not violations.empty and "block" in violations.columns and "lot" in violations.columns:
        v = violations.copy()
        v["block"] = v["block"].fillna("0")
        v["lot"] = v["lot"].fillna("0")
        v["bbl"] = make_bbl(pd.Series(["2"] * len(v)), v["block"], v["lot"])
        v_agg = (
            v.groupby("bbl")
            .agg(dob_violations_total=("isn_dob_bis_viol", "count"))
            .reset_index()
        )
    else:
        v_agg = pd.DataFrame(columns=["bbl", "dob_violations_total"])

    # return separately -- caller merges each to buildings on appropriate key
    return c_agg, v_agg


# ---------------------------------------------------------------------------
# Risk score (transparent weighted model)
# ---------------------------------------------------------------------------

WEIGHTS = {
    "hpd_door_open":         25,   # open self-closing door violations (heaviest)
    "hpd_door_violations":   10,   # door citation history -- past failures on
                                   # life-safety systems predict future failures
                                   # (the Twin Parks pattern: cited, closed, failed again)
    "hpd_class_c_open":      20,   # other open Class C violations
    "heat_density":          15,   # heat complaints per residential unit
    "age_flag":              15,   # pre-1974 high-rise (pre-sprinkler mandate)
    "dob_fire_complaints":   10,   # fire-related DOB complaints
    "exposure":               5,   # floors * units (mass casualty exposure)
}

def compute_risk(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()

    # ensure all expected columns exist
    for col in ["heat_complaint_count", "hpd_class_c_open", "hpd_door_open",
                "dob_fire_complaints", "hpd_class_c_total", "hpd_last_violation_date",
                "hpd_door_violations", "hpd_door_open", "heat_complaint_last"]:
        if col not in df.columns:
            df[col] = 0

    # coerce numeric columns that Socrata returns as strings
    df["yearbuilt"] = pd.to_numeric(df["yearbuilt"], errors="coerce")
    df["numfloors"] = pd.to_numeric(df["numfloors"], errors="coerce").fillna(1)
    df["unitsres"] = pd.to_numeric(df["unitsres"], errors="coerce").fillna(0)

    # heat complaint density per residential unit
    df["heat_density"] = df["heat_complaint_count"].fillna(0) / df["unitsres"].replace(0, 1)
    df["age_flag"] = ((df["yearbuilt"] < 1974) & (df["numfloors"] >= 6)).astype(float)

    # exposure factor
    df["exposure"] = (df["numfloors"] * df["unitsres"]).fillna(0)

    # normalize each component to 0-1 via log scaling -- damps outliers
    # (one building with 33 open violations) without flattening real
    # magnitude differences the way percentile ranks do
    import numpy as np

    def normalize(s: pd.Series) -> pd.Series:
        logged = np.log1p(s.clip(lower=0))
        mx = logged.max()
        return logged / mx if mx > 0 else logged

    for col, weight in WEIGHTS.items():
        raw = pd.to_numeric(df[col], errors="coerce").fillna(0)
        if col == "age_flag":
            df[f"_norm_{col}"] = raw * weight  # binary, no ranking needed
        else:
            df[f"_norm_{col}"] = normalize(raw) * weight

    df["risk_score"] = df[[f"_norm_{c}" for c in WEIGHTS]].sum(axis=1)
    # scale to 0-100
    df["risk_score"] = (df["risk_score"] / df["risk_score"].max() * 100).round(1)
    df["risk_rank"] = df["risk_score"].rank(ascending=False, method="min").astype(int)

    # human-readable factors string
    def top_factors(row):
        factors = []
        if row.get("hpd_door_open", 0) > 0:
            factors.append(f"{int(row['hpd_door_open'])} open self-closing door violation(s)")
        if row.get("hpd_door_violations", 0) > 0 and row.get("hpd_door_open", 0) == 0:
            factors.append(f"{int(row['hpd_door_violations'])} prior self-closing door citation(s)")
        if row.get("hpd_class_c_open", 0) > 0:
            factors.append(f"{int(row['hpd_class_c_open'])} open Class C violation(s)")
        if row.get("heat_complaint_count", 0) > 0:
            factors.append(f"{int(row['heat_complaint_count'])} heat complaints")
        if row.get("age_flag", 0):
            yr = int(row["yearbuilt"]) if pd.notna(row.get("yearbuilt")) else "unknown"
            flrs = int(row["numfloors"]) if pd.notna(row.get("numfloors")) else "?"
            factors.append(f"pre-1974 {flrs}-story high-rise (built {yr})")
        if row.get("dob_fire_complaints", 0) > 0:
            factors.append(f"{int(row['dob_fire_complaints'])} fire-related DOB complaint(s)")
        return "; ".join(factors) if factors else "no major flags"

    df["risk_factors"] = df.apply(top_factors, axis=1)
    return df


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

def main():
    print("=" * 60)
    print("FireSight NYC -- Data Pipeline")
    print("=" * 60)

    # parallel pulls
    results = {}
    pullers = {
        "311":           pull_311,
        "hpd":           pull_hpd,
        "hpd_doors":     pull_hpd_doors,
        "dob_complaints": pull_dob_complaints,
        "dob_violations": pull_dob_violations,
        "pluto":         pull_pluto,
    }
    with ThreadPoolExecutor(max_workers=5) as ex:
        futures = {ex.submit(fn): name for name, fn in pullers.items()}
        for future in as_completed(futures):
            name = futures[future]
            try:
                results[name] = future.result()
                print(f"[OK] {name}: {len(results[name]):,} rows")
            except Exception as e:
                print(f"[ERR] {name}: {e}")
                results[name] = pd.DataFrame()

    # aggregate to building level
    print("\nAggregating to building level...")
    agg_311 = aggregate_311(results["311"]) if not results["311"].empty else pd.DataFrame(columns=["bbl"])
    agg_hpd = aggregate_hpd(results["hpd"]) if not results["hpd"].empty else pd.DataFrame(columns=["bbl"])
    agg_doors = aggregate_hpd_doors(results["hpd_doors"]) if not results["hpd_doors"].empty else pd.DataFrame(columns=["bbl"])
    dob_c_agg, dob_v_agg = aggregate_dob(results["dob_complaints"], results["dob_violations"])

    # PLUTO as spine
    pluto = results["pluto"].copy()
    pluto["bbl"] = normalize_bbl(pluto["bbl"])
    pluto = pluto.drop_duplicates("bbl")

    # join on BBL
    buildings = (
        pluto
        .merge(agg_hpd, on="bbl", how="left")
        .merge(agg_doors, on="bbl", how="left")
        .merge(agg_311, on="bbl", how="left")
    )
    # DOB violations join via BBL
    if not dob_v_agg.empty:
        buildings = buildings.merge(dob_v_agg, on="bbl", how="left")
    # DOB complaints have no BBL -- aggregate at borough level as a scalar (simplified)
    if not dob_c_agg.empty:
        buildings["dob_fire_complaints"] = 0  # no BBL join possible without BIN crosswalk
        buildings["dob_complaints_total"] = 0

    # fill missing counts with 0
    count_cols = [c for c in buildings.columns if any(
        c.startswith(p) for p in ("hpd_", "heat_", "dob_")
    )]
    buildings[count_cols] = buildings[count_cols].fillna(0)

    print(f"Building spine: {len(buildings):,} unique BBLs")

    # locate Twin Parks
    twin_mask = buildings["address"].str.upper().str.contains("181 ST|181ST", na=False)
    twin_parks = buildings[twin_mask]
    if twin_parks.empty:
        # fallback: search by BBL prefix (Bronx block 3035 area)
        twin_parks = buildings[buildings["bbl"].str.startswith("2")]
        twin_parks = twin_parks[twin_parks["address"].str.upper().str.contains("181", na=False)]

    print(f"\nTwin Parks candidates:")
    if not twin_parks.empty:
        print(twin_parks[["bbl", "address", "yearbuilt", "numfloors", "unitsres"]].to_string())
    else:
        print("  Not found by address -- check PLUTO BBL manually")

    # compute risk scores
    print("\nComputing risk scores...")
    buildings = compute_risk(buildings)

    # save outputs
    buildings.to_csv(OUT_DIR / "buildings_scored.csv", index=False)
    print(f"Saved: {OUT_DIR}/buildings_scored.csv ({len(buildings):,} rows)")

    # top 50 for Foundry upload preview
    top50_cols = ["bbl", "address", "yearbuilt", "numfloors", "unitsres",
                  "risk_score", "risk_rank", "risk_factors",
                  "hpd_class_c_open", "hpd_door_open", "heat_complaint_count",
                  "dob_fire_complaints", "latitude", "longitude"]
    if "ownername" in buildings.columns:
        top50_cols.append("ownername")
    top50 = buildings.nsmallest(50, "risk_rank")[top50_cols]
    top50.to_csv(OUT_DIR / "top50_priority.csv", index=False)
    print(f"Saved: {OUT_DIR}/top50_priority.csv")

    # Twin Parks record
    if not twin_parks.empty:
        tp_bbls = twin_parks["bbl"].tolist()
        tp_scored = buildings[buildings["bbl"].isin(tp_bbls)]
        tp_scored.to_csv(OUT_DIR / "twin_parks_record.csv", index=False)
        print(f"\nTwin Parks (pre-2022 record):")
        for _, row in tp_scored.iterrows():
            print(f"  BBL {row['bbl']} | {row['address']}")
            print(f"  Risk score: {row['risk_score']} (rank #{row['risk_rank']} of {len(buildings):,})")
            print(f"  Factors: {row['risk_factors']}")

    # Foundry-ready CSVs (smaller slices)
    for name, df in [("hpd_violations", results["hpd"]),
                     ("hpd_door_violations", results["hpd_doors"]),
                     ("complaints_311", results["311"]),
                     ("dob_complaints",  results["dob_complaints"]),
                     ("dob_violations",  results["dob_violations"]),
                     ("pluto_bronx",     pluto)]:
        if not df.empty:
            path = OUT_DIR / f"{name}.csv"
            df.to_csv(path, index=False)
            size_mb = path.stat().st_size / 1e6
            print(f"Saved: {path} ({len(df):,} rows, {size_mb:.1f} MB)")

    print("\nDone. Upload everything in output/ to Foundry.")


if __name__ == "__main__":
    main()
