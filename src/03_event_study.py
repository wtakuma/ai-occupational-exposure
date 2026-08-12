"""
The econometrics layer: bin occupations into AIOE exposure quartiles, trace
employment growth 2020-2025, and estimate a pre/post difference-in-differences
around the late-2022 generative-AI diffusion point.

Data note: BLS's OEWS "Data Tables" (the multi-year download files) live only
on www.bls.gov, which blocks automated access from this environment, and the
BLS public API serves OEWS as a snapshot only (no history). The panel here is
therefore built from three real, independently-sourced OEWS cross-sections
(May 2020, May 2021, and the current API release, 2025) rather than a
continuous annual series -- see data/README.md. With only one post-diffusion
cross-section available, the design collapses to a long-difference DiD: the
change in log employment/wages from the 2020-21 pre-period average to 2025,
regressed on AI exposure.

Figures -> figures/fig5, fig6   Tables -> tables/table4, table5
"""
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import statsmodels.api as sm
import statsmodels.formula.api as smf

BASE_DIR = Path(__file__).resolve().parent.parent
PROC_DIR = BASE_DIR / "data" / "processed"
FIG_DIR = BASE_DIR / "figures"
TAB_DIR = BASE_DIR / "tables"

BLUE_SEQ = ["#c6dbef", "#6baed6", "#2171b5", "#08306b"]
INK = "#1a1a1a"
MUTED = "#6b7280"
ACCENT = "#c53030"

plt.rcParams.update({
    "figure.facecolor": "white",
    "axes.facecolor": "white",
    "axes.edgecolor": MUTED,
    "axes.labelcolor": INK,
    "text.color": INK,
    "xtick.color": INK,
    "ytick.color": INK,
    "axes.spines.top": False,
    "axes.spines.right": False,
    "font.size": 10,
})


def fig5_employment_growth_by_quartile(panel):
    base = panel[panel["year"] == 2020].set_index("OCC_CODE")["TOT_EMP"]
    idx = panel.copy()
    idx["emp_index"] = idx.apply(lambda r: 100 * r["TOT_EMP"] / base[r["OCC_CODE"]], axis=1)
    grp = idx.groupby(["year", "aioe_quartile"], observed=True)["emp_index"].mean().reset_index()

    q_labels = {1: "Q1 (lowest exposure)", 2: "Q2", 3: "Q3", 4: "Q4 (highest exposure)"}
    fig, ax = plt.subplots(figsize=(7.5, 5))
    for q in [1, 2, 3, 4]:
        sub = grp[grp["aioe_quartile"] == q]
        ax.plot(sub["year"], sub["emp_index"], marker="o", ms=5, lw=2, color=BLUE_SEQ[q - 1], label=q_labels[q])
    ax.axvline(2022.9, color=ACCENT, lw=1.2, ls="--")
    ax.text(2022.9, ax.get_ylim()[1], " ChatGPT / genAI\n diffusion", color=ACCENT, va="top", ha="left", fontsize=8.5)
    ax.set_xticks([2020, 2021, 2025])
    ax.set_xlabel("Year")
    ax.set_ylabel("Employment index (2020 = 100)")
    ax.set_title("Employment growth by AI-exposure quartile", loc="left")
    ax.legend(frameon=False, loc="upper left")
    fig.tight_layout()
    fig.savefig(FIG_DIR / "fig5_employment_growth_by_quartile.png", dpi=200)
    fig.savefig(FIG_DIR / "fig5_employment_growth_by_quartile.pdf")
    plt.close(fig)

    grp.pivot(index="year", columns="aioe_quartile", values="emp_index").to_csv(TAB_DIR / "table4_employment_index_by_quartile.csv")
    return grp


def long_difference_did(panel):
    """Collapse to one row per occupation: pre (2020-21 avg) vs post (2025),
    long-difference in log employment and log wages regressed on AI exposure."""
    pre = panel[panel["year"].isin([2020, 2021])].groupby("OCC_CODE").agg(
        emp_pre=("TOT_EMP", "mean"), wage_pre=("A_MEAN", "mean")
    )
    post = panel[panel["year"] == 2025].set_index("OCC_CODE")[
        ["TOT_EMP", "A_MEAN", "AIOE", "aioe_quartile", "OCC_TITLE", "gpt_exposure_beta", "gpt_exposure_gamma"]
    ]
    post = post.rename(columns={"TOT_EMP": "emp_post", "A_MEAN": "wage_post"})
    d = post.join(pre, how="inner")
    d["d_log_emp"] = np.log(d["emp_post"]) - np.log(d["emp_pre"])
    d["d_log_wage"] = np.log(d["wage_post"]) - np.log(d["wage_pre"])
    d["aioe_std"] = (d["AIOE"] - d["AIOE"].mean()) / d["AIOE"].std()
    d["gpt_std"] = (d["gpt_exposure_beta"] - d["gpt_exposure_beta"].mean()) / d["gpt_exposure_beta"].std()
    return d.reset_index()


def run_regressions(d):
    results = {}
    results["emp_continuous"] = smf.ols("d_log_emp ~ aioe_std", data=d).fit(cov_type="HC1")
    results["wage_continuous"] = smf.ols("d_log_wage ~ aioe_std", data=d).fit(cov_type="HC1")
    results["emp_quartile"] = smf.ols("d_log_emp ~ C(aioe_quartile, Treatment(reference=1))", data=d).fit(cov_type="HC1")
    results["wage_quartile"] = smf.ols("d_log_wage ~ C(aioe_quartile, Treatment(reference=1))", data=d).fit(cov_type="HC1")
    # robustness: same specs, swapping AIOE for the Eloundou et al. GPT-4 exposure score
    results["emp_gpt"] = smf.ols("d_log_emp ~ gpt_std", data=d.dropna(subset=["gpt_std"])).fit(cov_type="HC1")
    results["wage_gpt"] = smf.ols("d_log_wage ~ gpt_std", data=d.dropna(subset=["gpt_std"])).fit(cov_type="HC1")

    rows = []
    for name, res in results.items():
        for term, coef in res.params.items():
            rows.append({
                "spec": name, "term": term, "coef": coef, "se": res.bse[term],
                "pvalue": res.pvalues[term], "n": int(res.nobs), "r2": res.rsquared,
            })
    out = pd.DataFrame(rows)
    out.to_csv(TAB_DIR / "table5_diff_in_diff_results.csv", index=False)
    return results, out


def fig6_did_coefficients(results):
    fig, axes = plt.subplots(1, 2, figsize=(9, 4.5), sharey=False)
    for ax, spec, ylabel, title in zip(
        axes, ["emp_quartile", "wage_quartile"],
        ["Employment growth vs. Q1 (log points)", "Wage growth vs. Q1 (log points)"],
        ["Employment", "Wages"],
    ):
        res = results[spec]
        terms = [t for t in res.params.index if t != "Intercept"]
        coefs = [res.params[t] for t in terms]
        ci = res.conf_int().loc[terms]
        errs = [(coefs[i] - ci.iloc[i, 0], ci.iloc[i, 1] - coefs[i]) for i in range(len(terms))]
        errs = np.array(errs).T
        labels = [f"Q{t[-2]}" for t in terms]
        ax.errorbar(labels, coefs, yerr=errs, fmt="o", ms=7, color=BLUE_SEQ[3],
                     ecolor=MUTED, capsize=4, lw=1.5)
        ax.axhline(0, color=MUTED, lw=0.8)
        ax.set_ylabel(ylabel)
        ax.set_title(title, loc="left")
    fig.suptitle("2020–21 → 2025 growth by exposure quartile, relative to Q1 (lowest exposure)", fontsize=11)
    fig.tight_layout()
    fig.savefig(FIG_DIR / "fig6_did_coefficients.png", dpi=200)
    fig.savefig(FIG_DIR / "fig6_did_coefficients.pdf")
    plt.close(fig)


def main():
    panel = pd.read_csv(PROC_DIR / "occupation_balanced.csv")
    print(f"Balanced panel: {panel['OCC_CODE'].nunique()} occupations x {panel['year'].nunique()} years")

    print("fig5: employment growth by quartile")
    fig5_employment_growth_by_quartile(panel)

    print("Long-difference DiD (2020-21 avg -> 2025)")
    d = long_difference_did(panel)
    d.to_csv(PROC_DIR / "long_difference_panel.csv", index=False)
    corr = d["AIOE"].corr(d["gpt_exposure_beta"])
    print(f"corr(AIOE, GPT-4 exposure [Eloundou et al.]) = {corr:.3f}")
    results, table = run_regressions(d)
    print(table.to_string(index=False))

    print("fig6: DiD coefficient plot")
    fig6_did_coefficients(results)
    print("Done.")


if __name__ == "__main__":
    main()
