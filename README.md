# Mapping U.S. Occupational Exposure to AI: Employment and Wage Dynamics, 2020–2025

A short empirical study measuring which U.S. occupations, industries, and
states are most exposed to AI, and whether employment and wage trajectories
have diverged between high- and low-exposure occupations since the diffusion
of generative AI in late 2022.

**Author:** Wisdom Takumah — [webpage] — [LinkedIn] — wtakumah@gmail.com

## Motivation

Generative AI is beginning to reshape the labor market, but its effects are
uneven across occupations. This project combines public occupation-level
AI-exposure measures with detailed U.S. employment and wage data to (1) map
where exposure is concentrated and (2) test whether high-exposure occupations
have seen different employment and wage paths since 2022.

## Research question

Which occupations, industries, and states are most exposed to AI, and have
employment and wage dynamics diverged between high- and low-exposure
occupations after the diffusion of generative AI?

## Data

All data are public and free. Raw files are not committed; run
`python src/download_data.py` (or `python run_all.py` for the full pipeline)
to fetch them. See [`data/README.md`](data/README.md) for full source
details and a data-access caveat worth reading before trusting the panel.

| Source | What it provides | Where |
|---|---|---|
| BLS OEWS (May 2020, May 2021, latest) | Employment & wages by SOC occupation, national | bls.gov, via CRAN/GitHub mirrors + BLS API (see caveat below) |
| AI Occupational Exposure (AIOE) — Felten, Raj & Seamans | Exposure score by occupation (SOC), industry (NAICS), and county (FIPS) | [AIOE-Data/AIOE](https://github.com/AIOE-Data/AIOE) |
| GPT-4 exposure — Eloundou et al., "GPTs are GPTs" | Alternative task-level exposure score (robustness) | [openai/GPTs-are-GPTs](https://github.com/openai/GPTs-are-GPTs) |

## Method

1. **Merge exposure onto OEWS by SOC code** (`src/01_build_panel.py`) —
   the pandas data-cleaning showcase: reconciling three OEWS vintages, an
   O\*NET-SOC-to-SOC crosswalk for the GPT-4 scores, and building fixed
   AIOE exposure quartiles.
2. **Describe the exposure landscape** (`src/02_descriptives.py`) — rank
   occupations, industries, and states by exposure; plot the exposure-wage
   gradient.
3. **The econometrics** (`src/03_event_study.py`) — bin occupations into
   AIOE quartiles, trace employment 2020–2025, and estimate a long-difference
   regression (2020–21 average vs. 2025) around the late-2022 generative-AI
   diffusion point.

## Key findings

*(2025 cross-section, N ≈ 275 detailed occupations covering the AIOE- and
OEWS-matched, top-employment sample — see `data/README.md`.)*

- **Exposure concentrates in white-collar finance, analysis, and
  professional-services roles** — Financial Examiners, Accountants and
  Auditors, Financial Managers, Management Analysts — and correspondingly in
  finance/insurance/legal industries (Securities & Commodity Contracts,
  Legal Services, Accounting/Tax/Bookkeeping) and finance/policy-heavy
  states (DC, Massachusetts, New York, Virginia). Exposure is lowest in
  physical, hands-on industries (crop-production support, building services,
  construction trades).
- **Exposure correlates positively with pay**: AIOE and 2025 annual mean
  wage have a correlation of 0.48; each one-point increase in AIOE is
  associated with roughly $17,900 higher annual mean wage (fig. 1). AI
  exposure, at least as this literature has measured it so far, is
  concentrated among *better*-paid occupations, not worse-paid ones.
- **A mostly-null, measure-sensitive employment result (an honest
  ambiguity, not a clean finding)**: from 2020 to 2025, employment in the
  lowest-exposure quartile (Q1) grew only 4.8%, versus 17.5% (Q2), 12.0%
  (Q3), and 12.6% (Q4) in the higher-exposure quartiles — not a monotonic
  gradient, and only Q2-vs-Q1 is individually significant. With AIOE as the
  continuous exposure measure, a one-SD increase is associated with a
  statistically insignificant +0.7 log-point change in employment
  (p = 0.50) — no detectable effect. But swapping in the Eloundou et al.
  GPT-4 exposure score (robustness check, `emp_gpt` in table 5) flips this:
  a one-SD increase in GPT-4 exposure is associated with a marginally
  significant −2.5 log-point change in employment (p = 0.037). AIOE and the
  GPT-4 score are highly correlated (r = 0.84) but clearly not
  interchangeable here — the employment result should be read as fragile
  and measure-dependent, not as settled evidence either way.
- **A real, and more interesting, wage-growth gradient — running opposite to
  what an "AI is coming for high-exposure jobs" story would predict**: wages
  in low-exposure Q1 occupations grew 22.0% (nominal) from 2020–21 to 2025,
  versus 17.2% in high-exposure Q4 occupations, a 4.0-log-point gap
  significant at p < 0.001 (fig. 6, table 5). This lines up with the broader,
  well-documented post-pandemic "wage compression" story — nominal wage
  growth ran hottest at the bottom of the wage distribution over this exact
  period — and AI exposure happens to be strongly correlated with occupation
  wage level (see above), so this gradient is likely capturing that dynamic
  at least as much as anything specific to generative AI. **The design here
  is correlational, not causal**: with no true control group and only one
  post-diffusion cross-section, it cannot separate "generative AI compressed
  wage growth in exposed occupations" from "exposed occupations are
  high-wage occupations, and high-wage occupations had unusually slow
  nominal wage growth in this period for unrelated reasons." This result
  *does* replicate cleanly with the GPT-4 exposure score in place of AIOE
  (−1.7 log points per SD, p < 0.001, essentially identical to the AIOE
  estimate) — the more reassuring of the two econometric results.

See `/figures` for the six exhibits and `/tables` for the underlying numbers.
A general-reader write-up of these findings is in
[`manuscript/Which_Jobs_Is_AI_Actually_Coming_For.docx`](manuscript/Which_Jobs_Is_AI_Actually_Coming_For.docx).

## Reproducing this

```
pip install -r requirements.txt
python run_all.py          # download -> build panel -> descriptives -> event study
```

```
src/download_data.py       # fetch AIOE/AIIE/AIGE, GPT-4 exposure, OEWS cross-sections
src/01_build_panel.py      # clean & merge onto SOC codes -> data/processed/
src/02_descriptives.py     # figures 1-4, tables 1-3
src/03_event_study.py      # figures 5-6, tables 4-5
data/README.md             # data sources & the BLS access caveat, in detail
```

## Limitations

- **The panel is three cross-sections, not an annual series.** `www.bls.gov`
  blocks automated downloads from this environment, and the BLS API only
  serves OEWS's current release (no history) — see `data/README.md` for the
  full explanation. The analysis therefore compares 2020, 2021, and 2025
  rather than tracing a smooth 2019–2025 path, and the "event study" is
  really a long-difference DiD around one pre/post gap. Filling in
  2019/2022/2023/2024 by hand from BLS's data tables is the natural next
  step and `01_build_panel.py` will pick up any additional
  `oews_national_<year>.csv` files automatically.
- **Wage figures are nominal**, not inflation-adjusted; 2020–2025 spans a
  high-inflation period, so the levels overstate real wage growth for every
  quartile equally — the cross-quartile *gap* is the relevant number, not
  the levels.
- **Correlational, not causal.** No pre-trend check, no plausible control
  group untouched by 2020–2025 macro conditions (COVID recovery, the 2021–23
  low-wage boom, 2023–24 disinflation). Treat the wage-growth finding as
  suggestive, not a causal estimate of generative AI's effect.
- The 2025 OEWS cross-section covers a representative but incomplete set of
  ~275–300 of the ~830 detailed occupations (the largest-employment
  occupations, selected to fit the BLS public API's unregistered daily query
  cap) — see `data/README.md`.
