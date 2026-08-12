# Data

Raw files are not committed (see `.gitignore`); run `python src/download_data.py`
(or `python run_all.py` for the full pipeline) to fetch everything into
`data/raw/`.

## Sources

| Source | What it provides | Where |
|---|---|---|
| BLS OEWS, May 2020 | National, cross-industry employment & wages by 6-digit SOC | mirrored via CRAN package [`oews2020`](https://cran.r-project.org/package=oews2020) |
| BLS OEWS, May 2021 | Same, for 2021 | mirrored in [openai/GPTs-are-GPTs](https://github.com/openai/GPTs-are-GPTs) `data/national_May2021_dl.csv` |
| BLS OEWS, latest (2025) | Same, current release, ~300 largest occupations | [BLS Public Data API v2](https://www.bls.gov/developers/) (`api.bls.gov`) |
| AIOE / AIIE / AIGE | AI exposure scores by occupation (SOC), industry (NAICS), and county (FIPS) — Felten, Raj & Seamans (2021) | [AIOE-Data/AIOE](https://github.com/AIOE-Data/AIOE) |
| GPT-4 exposure scores | Task-level LLM exposure ratings by O\*NET-SOC occupation — Eloundou, Manning, Mishkin & Rock, "GPTs are GPTs" | [openai/GPTs-are-GPTs](https://github.com/openai/GPTs-are-GPTs) `data/occ_level.csv` |

## A data-access caveat, stated plainly

The BLS "OEWS Data Tables" — the normal way to get a clean multi-year national
panel — live only on `www.bls.gov`, which returns HTTP 403 (Akamai bot
protection) to every automated client tried from this environment (`curl`,
PowerShell's `Invoke-WebRequest`, and Claude's own web-fetch tool all blocked
identically). The BLS Public API (`api.bls.gov`) *is* reachable, but for the
OEWS program it only ever serves the current release — historical years return
`"No Data Available"` regardless of the `startyear`/`endyear` parameters or
API registration, which is a documented quirk of how BLS republishes OEWS
rather than a bug here.

So instead of one download, the occupation panel is built from **three
independently-sourced, genuine OEWS cross-sections** — May 2020, May 2021, and
the current (2025) release pulled live from the BLS API — rather than a
continuous 2019-2025 annual series. This is enough for a legitimate pre/post
comparison around the late-2022 generative-AI diffusion point (a
"long-difference" design: 2020-21 average vs. 2025), but not for a
year-by-year annual event study. See the Limitations section of the main
[README](../README.md) for how this shapes the econometrics.

If you want the full annual series, downloading the BLS "All industries,
national" XLSX files by hand for 2019/2022/2023/2024 from
[bls.gov/oes/tables.htm](https://www.bls.gov/oes/tables.htm) and dropping them
in `data/raw/` as `oews_national_<year>.csv` (same schema as the other years)
is the natural next step — `src/01_build_panel.py` will pick them up
automatically.

## Layout after running the pipeline

```
data/
  raw/         downloaded, unmodified source files (gitignored)
  processed/   cleaned, merged analysis-ready files (gitignored)
```
