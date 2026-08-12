"""
Clean and merge AI-exposure scores onto BLS OEWS occupation data by SOC code.

Produces (in data/processed/):
  - occupation_panel.csv   : OCC_CODE x year (2020, 2021, 2025) employment & wages,
                              merged with AIOE and GPT-4 (Eloundou) exposure scores
  - occupation_balanced.csv: same, restricted to occupations observed in all 3 years
                              (used for the quartile employment-growth / DiD analysis)
  - industry_exposure.csv  : AIIE scores by 4-digit NAICS industry
  - geography_exposure.csv : AIGE scores by county FIPS code (+ state aggregates)
"""
from pathlib import Path

import pandas as pd

BASE_DIR = Path(__file__).resolve().parent.parent
RAW_DIR = BASE_DIR / "data" / "raw"
PROC_DIR = BASE_DIR / "data" / "processed"
PROC_DIR.mkdir(parents=True, exist_ok=True)


def load_aioe():
    aioe = pd.read_excel(RAW_DIR / "AIOE_DataAppendix.xlsx", sheet_name="Appendix A")
    aioe = aioe.rename(columns={"SOC Code": "OCC_CODE", "Occupation Title": "AIOE_TITLE"})
    return aioe[["OCC_CODE", "AIOE_TITLE", "AIOE"]]


def load_aiie():
    aiie = pd.read_excel(RAW_DIR / "AIOE_DataAppendix.xlsx", sheet_name="Appendix B")
    aiie = aiie.rename(columns={"NAICS": "naics4", "Industry Title": "industry_title"})
    aiie.to_csv(PROC_DIR / "industry_exposure.csv", index=False)
    return aiie


def load_aige():
    aige = pd.read_excel(RAW_DIR / "AIOE_DataAppendix.xlsx", sheet_name="Appendix C")
    aige = aige.rename(columns={"FIPS Code": "fips", "Geographic Area": "area_name"})
    aige.to_csv(PROC_DIR / "geography_exposure.csv", index=False)
    return aige


def load_gpt_exposure():
    """Eloundou et al. GPT-4 exposure scores, aggregated from detailed
    O*NET-SOC codes (e.g. 11-1011.03) up to 6-digit SOC (11-1011) by simple mean."""
    df = pd.read_csv(RAW_DIR / "eloundou_occ_level.csv")
    df["OCC_CODE"] = df["O*NET-SOC Code"].str.split(".").str[0]
    agg = df.groupby("OCC_CODE", as_index=False).agg(
        gpt_exposure_beta=("dv_rating_beta", "mean"),
        gpt_exposure_gamma=("dv_rating_gamma", "mean"),
    )
    return agg


def load_oews_panel():
    frames = []
    frames.append(pd.read_csv(RAW_DIR / "oews_national_2020.csv")[["OCC_CODE", "OCC_TITLE", "TOT_EMP", "A_MEAN", "year"]])
    frames.append(pd.read_csv(RAW_DIR / "oews_national_2021.csv")[["OCC_CODE", "OCC_TITLE", "TOT_EMP", "A_MEAN", "year"]])
    latest = pd.read_csv(RAW_DIR / "oews_national_latest.csv")
    titles = pd.read_csv(RAW_DIR / "oews_national_2021.csv")[["OCC_CODE", "OCC_TITLE"]].drop_duplicates()
    latest = latest.merge(titles, on="OCC_CODE", how="left")
    frames.append(latest[["OCC_CODE", "OCC_TITLE", "TOT_EMP", "A_MEAN", "year"]])
    panel = pd.concat(frames, ignore_index=True)
    return panel


def main():
    aioe = load_aioe()
    load_aiie()
    load_aige()
    gpt = load_gpt_exposure()
    oews = load_oews_panel()

    panel = oews.merge(aioe, on="OCC_CODE", how="inner")
    panel = panel.merge(gpt, on="OCC_CODE", how="left")

    # exposure quartiles (fixed across years, based on the AIOE score)
    panel["aioe_quartile"] = pd.qcut(panel["AIOE"], 4, labels=[1, 2, 3, 4])

    panel = panel.sort_values(["OCC_CODE", "year"])
    panel.to_csv(PROC_DIR / "occupation_panel.csv", index=False)
    print(f"occupation_panel.csv: {panel.shape[0]} rows, {panel['OCC_CODE'].nunique()} occupations, years {sorted(panel['year'].unique())}")

    years_per_occ = panel.groupby("OCC_CODE")["year"].nunique()
    balanced_codes = years_per_occ[years_per_occ == panel["year"].nunique()].index
    balanced = panel[panel["OCC_CODE"].isin(balanced_codes)].copy()
    balanced.to_csv(PROC_DIR / "occupation_balanced.csv", index=False)
    print(f"occupation_balanced.csv: {balanced['OCC_CODE'].nunique()} occupations observed in all {panel['year'].nunique()} years")


if __name__ == "__main__":
    main()
