# Written with AI assistance (Claude, Anthropic). See AI_DISCLOSURE.md.
"""
PROJECT 2 - Tariff Winners & Losers Screen (S&P 500, 2025 tariff shocks)
Question: Which companies does the market treat as tariff-exposed, did fundamentals
(China/international revenue, imported inputs) justify it, and who has recovered since?

Step 1 (automatic): measure every S&P 500 stock's beta-adjusted reaction to four 2025
tariff events -> a "Tariff Sensitivity Score" (TSS).
Step 2 (automatic): run tariff_exposure_text.py (pre-tariff 10-K exposure for all names),
then rerun this script -> tests whether pre-tariff exposure explains the market's reaction.

Run:  python tariff_screen.py
Out:  output_tariff/
"""
import os

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import statsmodels.api as sm

from common import prices, sp500_constituents

OUT = "output_tariff"
MARKET = "SPY"

# (label, close BEFORE news, close AFTER reaction, sign: -1 = bad tariff news, +1 = relief)
EVENTS = [
    ("Feb 1 '25: tariffs on Canada/Mexico/China announced", "2025-01-31", "2025-02-03", -1),
    ("Apr 2 '25: 'Liberation Day' reciprocal tariffs",       "2025-04-02", "2025-04-08", -1),
    ("Apr 9 '25: 90-day pause",                               "2025-04-08", "2025-04-09", +1),
    ("May 12 '25: US-China Geneva truce",                     "2025-05-09", "2025-05-12", +1),
]
BETA_WINDOW = ("2024-01-01", "2024-12-31")   # clean pre-tariff year to estimate betas
RECOVERY_FROM = "2025-04-08"                  # the trough


def window_ret(px, start, end):
    """Close-to-close return between two dates (uses nearest trading day on/before)."""
    s = px.loc[:start].iloc[-1]
    e = px.loc[:end].iloc[-1]
    return e / s - 1


def main():
    os.makedirs(OUT, exist_ok=True)
    print("Fetching S&P 500 list and prices (takes ~1-2 min)...")
    uni = sp500_constituents()
    cache = "prices_tariff.pkl"
    if os.path.exists(cache):
        px = pd.read_pickle(cache)
    else:
        px = prices(uni["ticker"].tolist() + [MARKET], start="2023-12-01")
        px.to_pickle(cache)
    run(px, uni)


def run(px, uni):
    os.makedirs(OUT, exist_ok=True)
    rets = px.pct_change()

    # Betas from 2024 (before the tariff headlines)
    est = rets.loc[BETA_WINDOW[0]:BETA_WINDOW[1]]
    var_m = est[MARKET].var()
    raw_betas = est.drop(columns=MARKET).apply(lambda s: s.cov(est[MARKET]) / var_m)
    betas = 0.67 * raw_betas + 0.33   # Blume adjustment: shrink extreme betas toward 1

    df = uni.set_index("ticker").reindex(betas.index)
    df["beta_2024"] = betas
    score_parts = []
    for label, s, e, sign in EVENTS:
        r_stock = window_ret(px.drop(columns=MARKET), s, e)
        r_mkt = window_ret(px[MARKET], s, e)
        ar = (r_stock - df["beta_2024"] * r_mkt) * 100
        col = "AR: " + label.split(":")[0]
        df[col] = ar
        score_parts.append(sign * ar)    # bad news & fell, or relief & rallied -> positive = exposed

    # Tariff Sensitivity Score: average of standardized "exposed-like" reactions
    z = pd.concat(score_parts, axis=1)
    z = (z - z.mean()) / z.std()
    df["TSS"] = z.mean(axis=1)
    last = px.index[-1].strftime("%Y-%m-%d")
    df["excess_since_trough_pct"] = (window_ret(px.drop(columns=MARKET), RECOVERY_FROM, last)
                                     - window_ret(px[MARKET], RECOVERY_FROM, last)) * 100
    df["liberation_day_AR"] = df[[c for c in df.columns if c.startswith("AR: Apr 2")][0]]
    df = df.dropna(subset=["TSS"]).sort_values("TSS", ascending=False)
    df.to_csv(f"{OUT}/tariff_scores_all.csv")

    # Sector view
    sec = (df.groupby("sector")
             .agg(n=("TSS", "size"), median_TSS=("TSS", "median"),
                  median_libday_AR=("liberation_day_AR", "median"),
                  median_recovery=("excess_since_trough_pct", "median"))
             .sort_values("median_TSS", ascending=False))
    sec.to_csv(f"{OUT}/tariff_by_sector.csv")

    # Chart 1: sector bars
    fig, ax = plt.subplots(figsize=(8, 5))
    s2 = sec.sort_values("median_TSS")
    ax.barh(s2.index, s2["median_TSS"], color=["#c0392b" if v > 0 else "#2c7fb8" for v in s2["median_TSS"]])
    ax.axvline(0, color="black", lw=0.8)
    ax.set_xlabel("Median Tariff Sensitivity Score (higher = traded as more exposed)")
    ax.set_title("Which sectors did the market treat as tariff losers in 2025?")
    fig.tight_layout(); fig.savefig(f"{OUT}/chart_sector_tss.png", dpi=200); plt.close(fig)

    # Chart 2: overreaction test - Liberation Day hit vs recovery since the trough
    fig, ax = plt.subplots(figsize=(7, 5))
    ax.scatter(df["liberation_day_AR"], df["excess_since_trough_pct"], s=10, alpha=0.5)
    m = sm.OLS(df["excess_since_trough_pct"], sm.add_constant(df["liberation_day_AR"]), missing="drop").fit()
    xs = np.linspace(df["liberation_day_AR"].min(), df["liberation_day_AR"].max(), 50)
    ax.plot(xs, m.params.iloc[0] + m.params.iloc[1] * xs, color="#c0392b",
            label=f"slope {m.params.iloc[1]:.2f} (t={m.tvalues.iloc[1]:.1f})")
    ax.axhline(0, color="grey", lw=0.6); ax.axvline(0, color="grey", lw=0.6)
    ax.set_xlabel("Abnormal return, Apr 2-8 2025 (%)")
    ax.set_ylabel(f"Excess return vs SPY, Apr 8 2025 - {last} (%)")
    ax.set_title("Did the biggest tariff losers bounce back? (negative slope = overreaction)")
    ax.legend(); fig.tight_layout(); fig.savefig(f"{OUT}/chart_overreaction.png", dpi=200); plt.close(fig)

    print("\n=== 15 MOST tariff-sensitive (TSS) ===")
    print(df.head(15)[["name", "sector", "TSS", "liberation_day_AR", "excess_since_trough_pct"]].round(2).to_string())
    print("\n=== 15 LEAST tariff-sensitive / tariff winners ===")
    print(df.tail(15)[["name", "sector", "TSS", "liberation_day_AR", "excess_since_trough_pct"]].round(2).to_string())
    print(f"\nOverreaction regression: slope={m.params.iloc[1]:.2f}, t={m.tvalues.iloc[1]:.1f}, n={int(m.nobs)}")

    # Step 2: does PRE-shock 10-K exposure explain the market's reaction?
    if os.path.exists("exposure_text.csv"):
        ex = pd.read_csv("exposure_text.csv", index_col=0)
        cols = [c for c in ex.columns if c.endswith("_per10k")]
        d = df[["TSS", "sector"]].join(ex[cols], how="inner").dropna()
        X = pd.concat([np.log1p(d[cols]), pd.get_dummies(d["sector"], drop_first=True, dtype=float)], axis=1)
        fm = sm.OLS(d["TSS"], sm.add_constant(X)).fit(cov_type="HC1")
        print(f"\n=== Does pre-tariff 10-K language explain the reaction? (n={len(d)}, sector FE) ===")
        print(fm.summary2().tables[1].loc[cols].round(3).to_string())
        print(f"R-squared: {fm.rsquared:.2f}")
        d["predicted_TSS"] = fm.fittedvalues
        d["mispricing"] = d["TSS"] - d["predicted_TSS"]   # + = punished more than exposure justifies
        d = d.join(df[["name", "liberation_day_AR", "excess_since_trough_pct"]])
        d.sort_values("mispricing", ascending=False).to_csv(f"{OUT}/mispricing_ranked.csv")
        top = d.sort_values("mispricing", ascending=False)
        show = ["name", "sector", "TSS", "predicted_TSS", "excess_since_trough_pct"]
        print("\nPunished MORE than exposure justified (potential buys):")
        print(top.head(10)[show].round(2).to_string())
        print("\nPunished LESS than exposure justified (potential sells):")
        print(top.tail(10)[show].round(2).to_string())
        r = d["mispricing"].corr(d["excess_since_trough_pct"])
        print(f"\nCorr(mispricing, return since Apr 8 trough) = {r:.2f}  "
              "(positive = the market later corrected its overreaction)")
    else:
        print("\nNext: run tariff_exposure_text.py to build pre-tariff exposure, then rerun this.")
    print(f"All outputs in ./{OUT}/")


if __name__ == "__main__":
    main()
