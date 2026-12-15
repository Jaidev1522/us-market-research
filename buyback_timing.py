# Written with AI assistance (Claude, Anthropic). See AI_DISCLOSURE.md.
"""
PROJECT 5 - Buyback Timing Test (S&P 500, last ~10 fiscal years)
Question: Do companies buy back stock when it's cheap or when it's expensive?
Who are the best and worst capital allocators?

Method: for each fiscal year, take buyback dollars from the 10-K (SEC XBRL tag
PaymentsForRepurchaseOfCommonStock) and the stock's average price over that fiscal year.
  DWAP = dollar-weighted avg price paid = sum(buyback $) / sum(buyback $ / avg price)
  Benchmark = price paid by a "rules-based" buyer spending the same % of operating cash flow
              every year (same total $). Controls for growth: a naive equal-$ benchmark brands
              every fast grower (e.g. Nvidia) a bad timer simply because its cash flow rose.
  Timing score = DWAP / benchmark - 1  ->  negative = bought cheap (good), positive = bought high
Also: aggregate S&P buybacks by year vs the index level (do companies buy most at highs?).

Run:  python buyback_timing.py            (all S&P 500, ~3-5 min)
      python buyback_timing.py 100        (first 100 names, quick test)
Out:  output_buyback/
NOTE: set SEC_USER_AGENT in common.py to your name + email first (SEC requires it).
"""
import os
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

from common import prices, sec_get, sp500_constituents

OUT = "output_buyback"
TAGS = ["PaymentsForRepurchaseOfCommonStock", "PaymentsForRepurchaseOfEquity"]
CFO_TAGS = ["NetCashProvidedByUsedInOperatingActivities",
            "NetCashProvidedByUsedInOperatingActivitiesContinuingOperations"]
FIRST_FY_END = "2015-01-01"
MIN_YEARS = 5


def annual_buybacks(cik: int) -> pd.DataFrame:
    """Fiscal-year buyback $ and operating cash flow from 10-Ks: start, end, buyback, cfo."""
    facts = sec_get(f"https://data.sec.gov/api/xbrl/companyfacts/CIK{cik:010d}.json")
    gaap = facts.get("facts", {}).get("us-gaap", {})
    bb = _annual(gaap, TAGS, "buyback")
    cfo = _annual(gaap, CFO_TAGS, "cfo")
    if bb.empty or cfo.empty:
        return pd.DataFrame(columns=["start", "end", "buyback", "cfo"])
    # Years inside the buyback history with no reported repurchase count as $0 (a pause is a
    # timing decision too); years outside the first/last reported year are dropped.
    m = cfo.merge(bb[["end", "buyback"]], on="end", how="left")
    lo, hi = bb["end"].min(), bb["end"].max()
    m = m[(m["end"] >= lo) & (m["end"] <= hi)]
    m["buyback"] = m["buyback"].fillna(0.0)
    return m[["start", "end", "buyback", "cfo"]]


def _annual(gaap: dict, tags: list, name: str) -> pd.DataFrame:
    for tag in tags:
        if tag not in gaap:
            continue
        rows = pd.DataFrame(gaap[tag]["units"].get("USD", []))
        if rows.empty or "start" not in rows:
            continue
        rows = rows[rows["form"].isin(["10-K", "10-K/A"])].copy()
        rows["start"] = pd.to_datetime(rows["start"]); rows["end"] = pd.to_datetime(rows["end"])
        days = (rows["end"] - rows["start"]).dt.days
        rows = rows[(days > 340) & (days < 390)]                       # full fiscal years only
        rows = rows.sort_values("filed").drop_duplicates("end", keep="last")  # latest restatement
        rows = rows[rows["end"] >= FIRST_FY_END]
        if len(rows):
            return rows[["start", "end", "val"]].rename(columns={"val": name})
    return pd.DataFrame(columns=["start", "end", name])


def timing_for(bb: pd.DataFrame, px: pd.Series) -> dict | None:
    px = px.dropna()
    bb = bb.copy()
    bb["avg_px"] = [px.loc[s:e].mean() for s, e in zip(bb["start"], bb["end"])]
    bb = bb.dropna()
    bb = bb[bb["cfo"] > 0]
    if len(bb) < MIN_YEARS or bb["buyback"].sum() <= 0:
        return None
    # Benchmark buyer: spends the SAME SHARE of operating cash flow every year (same total $).
    # This controls for growth - a company whose cash flow 10x'd naturally buys more later.
    payout = bb["buyback"].sum() / bb["cfo"].sum()
    bench = bb["cfo"] * payout
    dwap = bb["buyback"].sum() / (bb["buyback"] / bb["avg_px"]).sum()
    bwap = bench.sum() / (bench / bb["avg_px"]).sum()
    return {"years": len(bb), "total_buyback_$bn": bb["buyback"].sum() / 1e9,
            "buyback_pct_of_CFO": payout * 100,
            "DWAP": dwap, "benchmark_price": bwap, "timing_score_pct": (dwap / bwap - 1) * 100,
            "first_fy_end": bb["end"].min().date(), "last_fy_end": bb["end"].max().date()}


def main():
    limit = int(sys.argv[1]) if len(sys.argv) > 1 else None
    os.makedirs(OUT, exist_ok=True)
    uni = sp500_constituents()
    if limit:
        uni = uni.head(limit)
    print(f"Universe: {len(uni)} companies. Pulling SEC buyback data...")
    panels = []
    for i, (t, name, sector, cik) in enumerate(uni.itertuples(index=False), 1):
        if pd.isna(cik):
            continue
        cik = int(cik)
        try:
            bb = annual_buybacks(cik)
        except Exception as exc:  # noqa: BLE001 - keep going on any single-company failure
            print(f"  skip {t}: {exc}")
            continue
        if len(bb):
            bb.insert(0, "ticker", t); bb["name"] = name; bb["sector"] = sector
            panels.append(bb)
        if i % 50 == 0:
            print(f"  {i}/{len(uni)} done")
    panel = pd.concat(panels, ignore_index=True)
    print("Pulling prices...")
    cache = "prices_buyback.pkl"
    if os.path.exists(cache):
        px = pd.read_pickle(cache)
    else:
        px = prices(panel["ticker"].unique().tolist() + ["SPY"], start="2013-06-01", adjusted=False)
        px.to_pickle(cache)
    run(panel, px)


def run(panel: pd.DataFrame, px: pd.DataFrame):
    os.makedirs(OUT, exist_ok=True)
    panel.to_csv(f"{OUT}/buyback_panel_raw.csv", index=False)
    meta = panel.drop_duplicates("ticker").set_index("ticker")[["name", "sector"]]

    rows = []
    for t, bb in panel.groupby("ticker"):
        if t not in px:
            continue
        res = timing_for(bb, px[t])
        if res:
            rows.append({"ticker": t, **meta.loc[t].to_dict(), **res})
    res = pd.DataFrame(rows).set_index("ticker")
    # Only judge meaningful buyers (>= $1bn cumulative) for the leaderboards
    # Dual share classes (e.g. GOOGL/GOOG, FOXA/FOX) report the same company-level buybacks;
    # keep one row per company so totals and counts aren't doubled.
    res = res.drop_duplicates(subset=["total_buyback_$bn", "first_fy_end", "last_fy_end"])
    big = res[res["total_buyback_$bn"] >= 1].sort_values("timing_score_pct")
    res.sort_values("timing_score_pct").to_csv(f"{OUT}/timing_scores_all.csv")
    big.head(15).to_csv(f"{OUT}/best_allocators.csv")
    big.tail(15).iloc[::-1].to_csv(f"{OUT}/worst_allocators.csv")
    sec = big.groupby("sector")["timing_score_pct"].agg(["median", "count"]).sort_values("median")
    sec.to_csv(f"{OUT}/timing_by_sector.csv")

    # Aggregate: total buybacks by fiscal-year-end calendar year vs SPY level
    panel = panel.copy()
    panel["year"] = pd.to_datetime(panel["end"]).dt.year
    agg = panel.groupby("year")["buyback"].sum() / 1e9
    spy = px["SPY"].dropna().groupby(px["SPY"].dropna().index.year).mean() if "SPY" in px else None

    # Chart 1: distribution of timing scores
    fig, ax = plt.subplots(figsize=(8, 5))
    ax.hist(big["timing_score_pct"].clip(-40, 40), bins=40, color="#2c7fb8")
    med = big["timing_score_pct"].median()
    ax.axvline(0, color="black", lw=0.8)
    ax.axvline(med, color="#c0392b", ls="--", label=f"median {med:+.1f}%")
    ax.set_xlabel("Timing score: avg price paid vs cash-flow-rule buyer (%)  [negative = bought cheap]")
    ax.set_ylabel("# companies"); ax.legend()
    ax.set_title(f"Do S&P 500 companies time their buybacks well? (n={len(big)}, >=$1bn bought)")
    fig.tight_layout(); fig.savefig(f"{OUT}/chart_timing_distribution.png", dpi=200); plt.close(fig)

    # Chart 2: buybacks vs market level
    if spy is not None:
        years = [y for y in agg.index if y in spy.index]
        fig, ax1 = plt.subplots(figsize=(8, 5))
        ax1.bar(years, agg.loc[years], color="#9ecae1", label="Total buybacks ($bn)")
        ax1.set_ylabel("Buybacks in sample ($bn)")
        ax2 = ax1.twinx()
        ax2.plot(years, spy.loc[years], color="#c0392b", marker="o", label="SPY avg price")
        ax2.set_ylabel("SPY average price")
        ax1.set_title("Companies buy back the most when the market is highest?")
        fig.tight_layout(); fig.savefig(f"{OUT}/chart_buybacks_vs_market.png", dpi=200); plt.close(fig)
        corr = pd.Series(agg.loc[years].values).corr(pd.Series(spy.loc[years].values))
        print(f"\nCorrelation of yearly buybacks with SPY level: {corr:.2f}")

    share_bad = (big["timing_score_pct"] > 0).mean() * 100
    print(f"\n=== HEADLINE: {share_bad:.0f}% of big buyers paid ABOVE their own average price; "
          f"median timing score {med:+.1f}% ===")
    cols = ["name", "sector", "total_buyback_$bn", "timing_score_pct"]
    print("\nBest allocators (bought cheap):"); print(big.head(10)[cols].round(1).to_string())
    print("\nWorst allocators (bought high):"); print(big.tail(10).iloc[::-1][cols].round(1).to_string())
    print(f"\nAll outputs in ./{OUT}/")


if __name__ == "__main__":
    main()
