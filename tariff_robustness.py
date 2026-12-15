# Written with AI assistance (Claude, Anthropic). See AI_DISCLOSURE.md.
"""
Robustness check for the tariff screen.

The main Tariff Sensitivity Score uses four 2025 events, including two relief rallies
(9 Apr and 12 May) that also fall inside the "return since the 8 Apr low" window.
This script rebuilds the score from the two sell-off events only (1 Feb and 2 Apr),
so the score and the recovery window don't overlap, and re-runs the test.

Run after tariff_screen.py and tariff_exposure_text.py:  python tariff_robustness.py
"""
import numpy as np
import pandas as pd
import statsmodels.api as sm
from scipy import stats

scores = pd.read_csv("output_tariff/tariff_scores_all.csv").set_index("Ticker")
ex = pd.read_csv("exposure_text.csv", index_col=0)
cols = [c for c in ex.columns if c.endswith("_per10k")]
events = ["AR: Feb 1 '25", "AR: Apr 2 '25", "AR: Apr 9 '25", "AR: May 12 '25"]
signs = np.array([-1, -1, 1, 1])            # falling on bad news / rallying on relief = exposed

z = scores[events] * signs
z = (z - z.mean()) / z.std()


def run(tss, label):
    d = pd.DataFrame({"TSS": tss, "sector": scores["sector"]}).join(ex[cols], how="inner").dropna()
    X = pd.concat([np.log1p(d[cols]), pd.get_dummies(d["sector"], drop_first=True, dtype=float)], axis=1)
    fit = sm.OLS(d["TSS"], sm.add_constant(X)).fit(cov_type="HC1")
    mis = d["TSS"] - fit.fittedvalues                       # punishment beyond exposure
    ret = scores["excess_since_trough_pct"].reindex(mis.index)
    ok = ret.notna()
    r, p = stats.pearsonr(mis[ok], ret[ok])
    fifths = ret[ok].groupby(pd.qcut(mis[ok], 5, labels=False)).median().round(1).tolist()
    print(f"{label}\n  China t = {fit.tvalues['china_per10k']:.2f}, R2 = {fit.rsquared:.2f}, "
          f"corr = {r:.2f} (p = {p:.3f})\n  median return vs S&P by fifth (least -> most over-punished): {fifths}\n")


run(z.mean(axis=1), "Main score (4 events)")
run(z.iloc[:, :2].mean(axis=1), "Sell-off events only (no overlap with the recovery window)")
