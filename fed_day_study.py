# Written with AI assistance (Claude, Anthropic). See AI_DISCLOSURE.md.
"""
PROJECT 1 - Fed-Day Event Study
Question: How much do US sectors move per unit of FOMC rate surprise, and did that
sensitivity change between the hiking cycle (2022-23) and the cut/hold era (2024-26)?

Surprise measure: change in the 2-year Treasury yield (FRED DGS2) on the FOMC decision day,
in basis points. The 2-year is the market's best read on the near-term policy path, so its
move on Fed day captures what was NOT already priced in.

Run:  python fed_day_study.py
Out:  output_fed/  (CSV tables + PNG charts)
"""
import os

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import statsmodels.api as sm

from common import fred_series, prices

OUT = "output_fed"

# FOMC statement days (day 2 of each meeting). Double-check against
# https://www.federalreserve.gov/monetarypolicy/fomccalendars.htm before publishing.
FOMC_DATES = [
    # 2022 hiking cycle
    "2022-01-26", "2022-03-16", "2022-05-04", "2022-06-15", "2022-07-27", "2022-09-21",
    "2022-11-02", "2022-12-14",
    # 2023
    "2023-02-01", "2023-03-22", "2023-05-03", "2023-06-14", "2023-07-26", "2023-09-20",
    "2023-11-01", "2023-12-13",
    # 2024 (cuts begin Sep)
    "2024-01-31", "2024-03-20", "2024-05-01", "2024-06-12", "2024-07-31", "2024-09-18",
    "2024-11-07", "2024-12-18",
    # 2025
    "2025-01-29", "2025-03-19", "2025-05-07", "2025-06-18", "2025-07-30", "2025-09-17",
    "2025-10-29", "2025-12-10",
    # 2026
    "2026-01-28", "2026-03-18", "2026-04-29", "2026-06-17", "2026-07-29", "2026-09-16",
    "2026-10-28", "2026-12-09",
]

SECTORS = {
    "SPY": "S&P 500", "XLF": "Financials", "KRE": "Regional banks", "XLRE": "Real estate",
    "XLU": "Utilities", "XLK": "Technology", "IWM": "Small caps", "XLY": "Cons. discretionary",
    "XLP": "Cons. staples", "XLV": "Health care", "XLI": "Industrials", "XLE": "Energy",
}
MARKET = "SPY"
EST_WINDOW = 250   # trading days used to estimate each sector's normal beta to SPY
GAP = 10           # days skipped between estimation window and the event
REGIME_SPLIT = "2024-01-01"
# Fed days dominated by unrelated bank-specific news -> excluded from the main results
# (full-sample results are still saved as a robustness check)
CONFOUNDED = {
    "2023-03-22": "SVB crisis: Yellen deposit-guarantee remarks during the press conference",
    "2024-01-31": "NYCB earnings collapse the same morning (regional banks -6%)",
}


def build_event_table(rets: pd.DataFrame, dy2: pd.Series, dates) -> pd.DataFrame:
    """One row per (event, ticker): raw return, abnormal return (market model), 3-day CAR."""
    rows = []
    idx = rets.index
    for d in pd.to_datetime(dates):
        if d not in idx or d not in dy2.index or pd.isna(dy2.loc[d]):
            continue
        i = idx.get_loc(d)
        if i - GAP - EST_WINDOW < 0 or i + 1 >= len(idx):
            continue
        est = rets.iloc[i - GAP - EST_WINDOW: i - GAP]
        win = rets.iloc[i - 1: i + 2]          # day -1, 0, +1
        for t in rets.columns:
            e = est[[t, MARKET]].dropna()
            if len(e) < 150:
                continue
            if t == MARKET:
                a, b = 0.0, 1.0
            else:
                b, a = np.polyfit(e[MARKET], e[t], 1)
            ar = win[t] - (a + b * win[MARKET])
            rows.append({
                "date": d, "ticker": t, "sector": SECTORS.get(t, t),
                "surprise_bp": dy2.loc[d],
                "raw_ret_pct": rets.loc[d, t] * 100,
                "abn_ret_pct": ar.iloc[1] * 100,
                "car_3d_pct": ar.sum() * 100,
            })
    return pd.DataFrame(rows)


def sensitivity(ev: pd.DataFrame, ycol: str, label: str) -> pd.DataFrame:
    """Regress returns on surprise per ticker. Coefficient reported per +10bp surprise."""
    out = []
    for t, g in ev.groupby("ticker"):
        if len(g) < 8:
            continue
        X = sm.add_constant(g["surprise_bp"] / 10)
        m = sm.OLS(g[ycol], X).fit(cov_type="HC1")
        out.append({"ticker": t, "sector": SECTORS.get(t, t), "sample": label, "n_meetings": len(g),
                    "pct_per_10bp": m.params.iloc[1], "t_stat": m.tvalues.iloc[1],
                    "ci_low": m.conf_int().iloc[1, 0], "ci_high": m.conf_int().iloc[1, 1],
                    "r2": m.rsquared})
    return pd.DataFrame(out)


def main():
    os.makedirs(OUT, exist_ok=True)
    print("Downloading 2-year Treasury yield and sector ETF prices...")
    try:
        dgs2 = fred_series("DGS2")
        dy2 = dgs2.diff() * 100  # percentage points -> basis points
        print("  surprise source: FRED DGS2 (2-yr constant-maturity yield)")
    except Exception:  # FRED sometimes times out for scripts -> market-based fallback
        zt = prices(["ZT=F"], start="2020-06-01")["ZT=F"]
        # 2-yr T-note futures: yield change ~= -(price % change) / duration (~1.9 yrs)
        dy2 = -(zt.pct_change()) / 1.9 * 10000
        print("  surprise source: 2-yr Treasury futures (ZT=F), implied yield change")
    px = prices(list(SECTORS), start="2020-06-01")
    rets = px.pct_change().dropna(how="all")
    run(rets, dy2)


def run(rets, dy2):
    os.makedirs(OUT, exist_ok=True)
    ev_all = build_event_table(rets, dy2, FOMC_DATES)
    ev_all.to_csv(f"{OUT}/event_level_returns.csv", index=False)
    sensitivity(ev_all, "raw_ret_pct", "full incl. confounded days").sort_values("pct_per_10bp") \
        .to_csv(f"{OUT}/robustness_full_sample.csv", index=False)
    ev = ev_all[~ev_all["date"].isin(pd.to_datetime(list(CONFOUNDED)))]
    print(f"Excluded confounded days: {', '.join(CONFOUNDED)}")
    n_events = ev["date"].nunique()
    print(f"Usable FOMC meetings: {n_events}")

    # 1) Headline: raw sensitivity of each sector to a +10bp hawkish surprise
    raw = sensitivity(ev, "raw_ret_pct", "full")
    # 2) Relative to the market: abnormal return sensitivity (who moves MORE than beta implies)
    abn = sensitivity(ev[ev.ticker != MARKET], "abn_ret_pct", "full")
    # 3) Regime split: hiking cycle vs cut/hold era
    early = sensitivity(ev[ev.date < REGIME_SPLIT], "raw_ret_pct", "2022-23 hiking")
    late = sensitivity(ev[ev.date >= REGIME_SPLIT], "raw_ret_pct", "2024-26 cut/hold")

    raw.sort_values("pct_per_10bp").to_csv(f"{OUT}/sensitivity_raw.csv", index=False)
    abn.sort_values("pct_per_10bp").to_csv(f"{OUT}/sensitivity_vs_market.csv", index=False)
    regime = pd.concat([early, late]).pivot(index="sector", columns="sample", values="pct_per_10bp")
    regime.to_csv(f"{OUT}/sensitivity_by_regime.csv")

    # Biggest surprises table (good for the memo narrative)
    surpr = (ev[ev.ticker == MARKET][["date", "surprise_bp", "raw_ret_pct"]]
             .rename(columns={"raw_ret_pct": "SPY_ret_pct"})
             .reindex(ev[ev.ticker == MARKET]["surprise_bp"].abs().sort_values(ascending=False).index)
             .head(10))
    surpr.to_csv(f"{OUT}/top10_surprises.csv", index=False)

    # Chart 1: sensitivity bar chart with 95% CI
    r = raw.sort_values("pct_per_10bp")
    fig, ax = plt.subplots(figsize=(8, 5))
    ax.barh(r["sector"], r["pct_per_10bp"],
            xerr=[r["pct_per_10bp"] - r["ci_low"], r["ci_high"] - r["pct_per_10bp"]],
            color=["#c0392b" if v < 0 else "#2c7fb8" for v in r["pct_per_10bp"]], capsize=3)
    ax.axvline(0, color="black", lw=0.8)
    ax.set_xlabel("% return on Fed day per +10bp surprise in 2-yr yield")
    ax.set_title(f"Sector sensitivity to FOMC surprises ({n_events} meetings, 2022-26)")
    fig.tight_layout(); fig.savefig(f"{OUT}/chart_sensitivity.png", dpi=200); plt.close(fig)

    # Chart 2: regime comparison
    fig, ax = plt.subplots(figsize=(8, 5))
    regime.sort_values(regime.columns[0]).plot.barh(ax=ax)
    ax.axvline(0, color="black", lw=0.8)
    ax.set_xlabel("% return per +10bp surprise")
    ax.set_title("Did rate sensitivity change after the hiking cycle?")
    fig.tight_layout(); fig.savefig(f"{OUT}/chart_regimes.png", dpi=200); plt.close(fig)

    # Chart 2b: beyond-beta sensitivity (who moves more/less than its normal beta implies)
    a2 = abn.sort_values("pct_per_10bp")
    fig, ax = plt.subplots(figsize=(8, 5))
    ax.barh(a2["sector"], a2["pct_per_10bp"],
            xerr=[a2["pct_per_10bp"] - a2["ci_low"], a2["ci_high"] - a2["pct_per_10bp"]],
            color=["#c0392b" if v < 0 else "#2ca25f" for v in a2["pct_per_10bp"]], capsize=3)
    ax.axvline(0, color="black", lw=0.8)
    ax.set_xlabel("Abnormal return (vs. beta-implied) per +10bp surprise, %")
    ax.set_title("Beyond beta: true rate plays vs. rate hedges on Fed day")
    fig.tight_layout(); fig.savefig(f"{OUT}/chart_beyond_beta.png", dpi=200); plt.close(fig)

    # Chart 3: scatter for the most rate-sensitive sector
    worst = raw.sort_values("pct_per_10bp").iloc[0]["ticker"]
    g = ev[ev.ticker == worst]
    fig, ax = plt.subplots(figsize=(7, 5))
    ax.scatter(g["surprise_bp"], g["raw_ret_pct"])
    b, a = np.polyfit(g["surprise_bp"], g["raw_ret_pct"], 1)
    xs = np.linspace(g["surprise_bp"].min(), g["surprise_bp"].max(), 50)
    ax.plot(xs, a + b * xs, color="#c0392b")
    for _, row in g.reindex(g["surprise_bp"].abs().sort_values().index[-3:]).iterrows():
        ax.annotate(row["date"].strftime("%b %Y"), (row["surprise_bp"], row["raw_ret_pct"]), fontsize=8)
    ax.axhline(0, color="grey", lw=0.6); ax.axvline(0, color="grey", lw=0.6)
    ax.set_xlabel("2-yr yield change on Fed day (bp)"); ax.set_ylabel("Return (%)")
    ax.set_title(f"{SECTORS[worst]} ({worst}) vs FOMC surprise")
    fig.tight_layout(); fig.savefig(f"{OUT}/chart_scatter_{worst}.png", dpi=200); plt.close(fig)

    print("\n=== HEADLINE: % move per +10bp hawkish surprise ===")
    print(raw.sort_values("pct_per_10bp")[["sector", "pct_per_10bp", "t_stat", "r2"]]
          .round(2).to_string(index=False))
    print("\n=== Regime comparison ===")
    print(regime.round(2).to_string())
    print(f"\nAll outputs saved in ./{OUT}/")


if __name__ == "__main__":
    main()
