"""
Download raw data for the AI-exposure project.

Sources (all public):
  - AIOE / AIIE / AIGE indices (Felten, Raj & Seamans):
      github.com/AIOE-Data/AIOE  -> AIOE_DataAppendix.xlsx
  - GPT-4 occupational exposure scores (Eloundou, Manning, Mishkin & Rock,
    "GPTs are GPTs"):
      github.com/openai/GPTs-are-GPTs -> data/occ_level.csv
  - BLS Occupational Employment and Wage Statistics (OEWS), national,
    cross-industry, detailed (6-digit SOC) occupations:
      * May 2020 -> CRAN package `oews2020` (R data package mirroring the
        official BLS release; www.bls.gov itself blocks automated
        downloads from this environment, see data/README.md)
      * May 2021 -> mirrored in github.com/openai/GPTs-are-GPTs as
        data/national_May2021_dl.csv
      * Latest available year -> BLS Public Data API v2 (api.bls.gov),
        queried directly for a representative set of occupations.

Run: python src/download_data.py
"""
import io
import json
import sys
import tarfile
import time
from pathlib import Path

import pandas as pd
import requests

BASE_DIR = Path(__file__).resolve().parent.parent
RAW_DIR = BASE_DIR / "data" / "raw"
RAW_DIR.mkdir(parents=True, exist_ok=True)

HEADERS = {"User-Agent": "Mozilla/5.0 (research data collection; contact wtakumah@gmail.com)"}
TIMEOUT = 60

N_OCCUPATIONS = 300  # top-N detailed occupations by May-2021 national employment
BLS_API_URL = "https://api.bls.gov/publicAPI/v2/timeseries/data/"
BLS_SERIES_PER_QUERY = 25   # unregistered BLS API cap
BLS_QUERY_DELAY_SEC = 1.0
DATATYPES = {"01": "TOT_EMP", "04": "A_MEAN"}  # employment, annual mean wage


def _get(url, dest, binary=True):
    if dest.exists():
        print(f"  [skip] {dest.name} already exists")
        return
    print(f"  downloading {url}")
    r = requests.get(url, headers=HEADERS, timeout=TIMEOUT)
    r.raise_for_status()
    mode = "wb" if binary else "w"
    with open(dest, mode) as f:
        f.write(r.content if binary else r.text)


def download_aioe():
    print("[1/5] AIOE / AIIE / AIGE (Felten, Raj & Seamans)")
    _get(
        "https://raw.githubusercontent.com/AIOE-Data/AIOE/main/AIOE_DataAppendix.xlsx",
        RAW_DIR / "AIOE_DataAppendix.xlsx",
    )


def download_eloundou():
    print("[2/5] GPT-4 exposure scores (Eloundou et al., 'GPTs are GPTs')")
    _get(
        "https://raw.githubusercontent.com/openai/GPTs-are-GPTs/main/data/occ_level.csv",
        RAW_DIR / "eloundou_occ_level.csv",
    )


def download_oews_2021():
    print("[3/5] OEWS national, May 2021 (mirrored, openai/GPTs-are-GPTs)")
    _get(
        "https://raw.githubusercontent.com/openai/GPTs-are-GPTs/main/data/national_May2021_dl.csv",
        RAW_DIR / "oews_national_2021_raw.csv",
    )
    df = pd.read_csv(RAW_DIR / "oews_national_2021_raw.csv")
    df = df[(df["O_GROUP"].str.lower() == "detailed") & (df["NAICS"].astype(str).isin(["0", "000000"]))]
    for col in ["TOT_EMP", "A_MEAN"]:
        df[col] = pd.to_numeric(df[col].astype(str).str.replace(",", ""), errors="coerce")
    out = df[["OCC_CODE", "OCC_TITLE", "TOT_EMP", "A_MEAN"]].copy()
    out["year"] = 2021
    out.to_csv(RAW_DIR / "oews_national_2021.csv", index=False)
    print(f"  -> {len(out)} detailed occupations")


def download_oews_2020():
    print("[4/5] OEWS national, May 2020 (CRAN package oews2020)")
    out_csv = RAW_DIR / "oews_national_2020.csv"
    if out_csv.exists():
        print(f"  [skip] {out_csv.name} already exists")
        return
    tar_path = RAW_DIR / "oews2020_src.tar.gz"
    _get("https://cran.r-project.org/src/contrib/oews2020_1.0.0.tar.gz", tar_path)

    import pyreadr

    extract_dir = RAW_DIR / "_oews2020_extract"
    extract_dir.mkdir(exist_ok=True)
    with tarfile.open(tar_path) as tf:
        member = [m for m in tf.getmembers() if m.name.endswith("oews2020.rda")][0]
        tf.extract(member, extract_dir)
        rda_path = extract_dir / member.name

    res = pyreadr.read_r(str(rda_path))
    df = res["oews2020"]
    df = df[(df["AREA"] == 99) & (df["NAICS"].astype(str) == "000000") & (df["O_GROUP"] == "detailed")]
    out = df[["OCC_CODE", "OCC_TITLE", "TOT_EMP", "A_MEAN"]].copy()
    out["year"] = 2020
    out.to_csv(out_csv, index=False)
    print(f"  -> {len(out)} detailed occupations")


def _select_occupations():
    """Top-N detailed occupations by May-2021 employment, restricted to
    occupations also scored by AIOE, used for the BLS API pull."""
    aioe = pd.read_excel(RAW_DIR / "AIOE_DataAppendix.xlsx", sheet_name="Appendix A")
    oews21 = pd.read_csv(RAW_DIR / "oews_national_2021.csv")
    merged = oews21.merge(aioe, left_on="OCC_CODE", right_on="SOC Code", how="inner")
    merged = merged.sort_values("TOT_EMP", ascending=False).head(N_OCCUPATIONS)
    return sorted(merged["OCC_CODE"].tolist())


def download_oews_latest_via_api():
    print("[5/5] OEWS national, latest year (BLS Public Data API)")
    out_csv = RAW_DIR / "oews_national_latest.csv"
    ckpt_path = RAW_DIR / "_bls_api_checkpoint.json"

    occ_codes = _select_occupations()
    checkpoint = {}
    if ckpt_path.exists():
        checkpoint = json.loads(ckpt_path.read_text())

    series_ids = []
    for occ in occ_codes:
        occ_nohyphen = occ.replace("-", "")
        for dt in DATATYPES:
            sid = f"OEUN0000000000000{occ_nohyphen}{dt}"
            if sid not in checkpoint:
                series_ids.append(sid)

    if not series_ids:
        print("  [skip] all series already fetched, see checkpoint")
    else:
        print(f"  fetching {len(series_ids)} series ({len(occ_codes)} occupations x {len(DATATYPES)} datatypes)")
        quota_hit = False
        for i in range(0, len(series_ids), BLS_SERIES_PER_QUERY):
            batch = series_ids[i : i + BLS_SERIES_PER_QUERY]
            resp = requests.post(
                BLS_API_URL,
                json={"seriesid": batch},
                headers={"Content-Type": "application/json"},
                timeout=TIMEOUT,
            )
            data = resp.json()
            if data.get("status") != "REQUEST_SUCCEEDED":
                print(f"  [!] BLS API stopped: {data.get('message')}")
                quota_hit = True
                break
            for s in data["Results"]["series"]:
                if s["data"]:
                    checkpoint[s["seriesID"]] = s["data"][0]  # latest point
            ckpt_path.write_text(json.dumps(checkpoint))
            print(f"    batch {i // BLS_SERIES_PER_QUERY + 1}: {len(batch)} series ok")
            time.sleep(BLS_QUERY_DELAY_SEC)
        if quota_hit:
            print("  [!] BLS API daily query limit reached before all series were fetched.")
            print("      Re-run this script again (checkpoint is saved) once the daily quota resets.")

    # assemble whatever has been collected so far into a tidy csv
    rows = []
    for sid, point in checkpoint.items():
        occ = sid[17:23]
        occ_soc = f"{occ[:2]}-{occ[2:]}"
        dt = sid[23:25]
        rows.append({"OCC_CODE": occ_soc, "datatype": DATATYPES.get(dt, dt), "value": point["value"], "year": int(point["year"])})
    if rows:
        wide = pd.DataFrame(rows).pivot_table(index=["OCC_CODE", "year"], columns="datatype", values="value", aggfunc="first").reset_index()
        wide["TOT_EMP"] = pd.to_numeric(wide.get("TOT_EMP"), errors="coerce")
        wide["A_MEAN"] = pd.to_numeric(wide.get("A_MEAN"), errors="coerce")
        wide.to_csv(out_csv, index=False)
        print(f"  -> {len(wide)} occupations x years written to {out_csv.name}")
    else:
        print("  [!] no data collected yet")


if __name__ == "__main__":
    download_aioe()
    download_eloundou()
    download_oews_2021()
    download_oews_2020()
    download_oews_latest_via_api()
    print("\nDone. Raw files are in data/raw/.")
