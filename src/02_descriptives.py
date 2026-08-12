"""
Descriptive layer: rank occupations, industries, and states by AI exposure;
plot the exposure-vs-wage gradient.

Figures -> figures/fig1..fig4   Tables -> tables/table1..table3
"""
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

BASE_DIR = Path(__file__).resolve().parent.parent
PROC_DIR = BASE_DIR / "data" / "processed"
FIG_DIR = BASE_DIR / "figures"
TAB_DIR = BASE_DIR / "tables"
FIG_DIR.mkdir(exist_ok=True)
TAB_DIR.mkdir(exist_ok=True)

BLUE_SEQ = ["#c6dbef", "#6baed6", "#2171b5", "#08306b"]  # ColorBrewer Blues, 4-class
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


def fig1_exposure_wage_gradient(panel):
    latest = panel[panel["year"] == panel["year"].max()].copy()
    fig, ax = plt.subplots(figsize=(7, 5))
    for q in [1, 2, 3, 4]:
        sub = latest[latest["aioe_quartile"] == q]
        ax.scatter(sub["AIOE"], sub["A_MEAN"] / 1000, s=np.sqrt(sub["TOT_EMP"]) / 15,
                   color=BLUE_SEQ[q - 1], alpha=0.75, edgecolor="white", linewidth=0.3,
                   label=f"Q{q}")
    b, a = np.polyfit(latest["AIOE"], latest["A_MEAN"] / 1000, 1)
    xs = np.linspace(latest["AIOE"].min(), latest["AIOE"].max(), 100)
    ax.plot(xs, a + b * xs, color=ACCENT, lw=2, label="Fitted trend")
    ax.set_xlabel("AI Occupational Exposure (AIOE score)")
    ax.set_ylabel("Annual mean wage ($000s)")
    ax.set_title(f"Exposure–wage gradient across U.S. occupations, {int(latest['year'].iloc[0])}", loc="left")
    ax.legend(title="Exposure quartile", frameon=False, loc="upper left")
    fig.tight_layout()
    fig.savefig(FIG_DIR / "fig1_exposure_wage_gradient.png", dpi=200)
    fig.savefig(FIG_DIR / "fig1_exposure_wage_gradient.pdf")
    plt.close(fig)

    corr = latest["AIOE"].corr(latest["A_MEAN"])
    print(f"  fig1: corr(AIOE, annual mean wage) = {corr:.3f}, slope = {b:.2f} ($000s per AIOE point)")
    return corr, b


def fig2_top_occupations(panel):
    latest = panel[panel["year"] == panel["year"].max()].copy()
    top = latest.sort_values("AIOE", ascending=False).head(15).sort_values("AIOE")
    fig, ax = plt.subplots(figsize=(9, 5.5))
    ax.barh(top["OCC_TITLE"], top["AIOE"], color=BLUE_SEQ[3])
    ax.set_xlabel("AIOE score")
    ax.set_title("15 most AI-exposed occupations (by AIOE)", loc="left")
    fig.tight_layout()
    fig.savefig(FIG_DIR / "fig2_top_occupations_exposure.png", dpi=200)
    fig.savefig(FIG_DIR / "fig2_top_occupations_exposure.pdf")
    plt.close(fig)

    ranking = latest.sort_values("AIOE", ascending=False)[["OCC_CODE", "OCC_TITLE", "AIOE", "TOT_EMP", "A_MEAN"]]
    ranking.to_csv(TAB_DIR / "table1_occupation_exposure_ranking.csv", index=False)


def fig3_industry_exposure():
    aiie = pd.read_csv(PROC_DIR / "industry_exposure.csv")
    top = aiie.sort_values("AIIE", ascending=False).head(10)
    bottom = aiie.sort_values("AIIE", ascending=True).head(10)
    combo = pd.concat([bottom.assign(group="Least exposed"), top.assign(group="Most exposed")])
    combo = combo.sort_values("AIIE")

    fig, ax = plt.subplots(figsize=(10, 6))
    colors = [ACCENT if g == "Least exposed" else BLUE_SEQ[3] for g in combo["group"]]
    ax.barh(combo["industry_title"], combo["AIIE"], color=colors)
    ax.set_xlabel("AIIE score")
    ax.set_title("Least- and most-exposed industries (AIIE)", fontsize=13)
    ax.axvline(0, color=MUTED, lw=0.8)
    fig.tight_layout()
    fig.savefig(FIG_DIR / "fig3_industry_exposure.png", dpi=200)
    fig.savefig(FIG_DIR / "fig3_industry_exposure.pdf")
    plt.close(fig)

    aiie.sort_values("AIIE", ascending=False).to_csv(TAB_DIR / "table2_industry_exposure_ranking.csv", index=False)


def fig4_geography_exposure():
    aige = pd.read_csv(PROC_DIR / "geography_exposure.csv")
    states = aige[aige["fips"] % 1000 == 0].copy()
    states = states[~states["area_name"].str.match(r"^\d")]  # drop any stray non-state rows
    top = states.sort_values("AIGE", ascending=False).head(15).sort_values("AIGE")

    fig, ax = plt.subplots(figsize=(7.5, 5.5))
    ax.barh(top["area_name"], top["AIGE"], color=BLUE_SEQ[3])
    ax.set_xlabel("AIGE score")
    ax.set_title("15 most AI-exposed U.S. states (AIGE, county-based index)", loc="left", fontsize=13)
    fig.tight_layout()
    fig.savefig(FIG_DIR / "fig4_geography_exposure.png", dpi=200)
    fig.savefig(FIG_DIR / "fig4_geography_exposure.pdf")
    plt.close(fig)

    states.sort_values("AIGE", ascending=False).to_csv(TAB_DIR / "table3_geography_exposure_ranking.csv", index=False)


def main():
    panel = pd.read_csv(PROC_DIR / "occupation_panel.csv")
    print("fig1: exposure-wage gradient")
    fig1_exposure_wage_gradient(panel)
    print("fig2: top exposed occupations")
    fig2_top_occupations(panel)
    print("fig3: industry exposure (AIIE)")
    fig3_industry_exposure()
    print("fig4: geographic exposure (AIGE, state-level)")
    fig4_geography_exposure()
    print("Done.")


if __name__ == "__main__":
    main()
