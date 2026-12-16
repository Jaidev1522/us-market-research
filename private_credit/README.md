# Private Credit Stress Monitor

Is the market pricing more or less credit damage into listed BDCs than their own loan books support, and which banks are exposed to the BDCs where the answer is worst?

**Memo:** [Private_Credit_memo_Jaidev_Parhar.pdf](../memos/Private_Credit_memo_Jaidev_Parhar.pdf) · **Tear sheets:** [Private_Credit_tear_sheets_Q3_2026.pdf](Private_Credit_tear_sheets_Q3_2026.pdf)

![Back-test results](output/chart_backtest.png)

## Findings (43 BDCs, 814 SEC filings, Q4 2021 to Q3 2026)

| Finding | Result |
|---|---|
| Filings predict losses | 57% of the most-stressed third cut NAV by 5%+ within a year, vs 19% of the least-stressed; they lagged the median BDC by about 9 points over 12 months |
| The market overshoots | The largest-gap third beat the smallest-gap third by about 13 points over 12 months (bootstrap 90% range +10 to +15), with no difference in NAV cuts |
| Robustness | Holds for survivors only, 2023+ only, and with five venture lenders added (48 BDCs) |
| Bank exposure | $55.1bn of BDC credit facilities mapped to 60+ lenders; the largest (JPMorgan, $3.0bn) is about 1% of its tangible equity |
| Q3 2026 | Largest gaps: PSEC, BCIC, SCM. Smallest: CSWC, MAIN, FDUS |

Caveat: the headline gap uses each BDC's own average P/NAV from Jan 2023 to Jun 2025, which overlaps the test period. The trailing-baseline and regression versions avoid that and are much weaker; most of the return signal is the discount closing back toward normal.

## Method

1. **Stress data (SEC EDGAR, `sec/`).** Each 10-Q/10-K since Q3 2022 tags every loan in the schedule of investments. The parser rebuilds the loan list (dropping subtotals, duplicate issuer rows and JV schedules), keeps debt only, and matches loans quarter to quarter. Earlier quarters and untagged items are read from the filing text. Four measures per filing: non-accruals, PIK share, amendments (new PIK or maturity pushed out 90+ days, capped at 15%) and debt marked below 90% of par.
2. **Model (`model/`).** Stress score = average cross-sectional z-score of the four measures (at least 2). Supported markdown = 10% × stressed loans at fair value ÷ net assets (5% and 30% as sensitivities). Market-implied markdown = 1 − P/NAV ÷ the BDC's own calm-period P/NAV, with price taken at the first month-end after each filing. Gap = market-implied − supported.
3. **Back-test (`model/`).** Each quarter, BDCs are split into thirds by each signal and followed for NAV falls, dividend cuts, non-accrual jumps and relative total returns. Robustness: BDC-clustered bootstrap, survivors only, 2023+ only, venture lenders added.
4. **Bank map (`bank_map/`).** 67 credit facilities from 10-Q/10-K debt notes; lender lists from credit-agreement signature pages (full for 10 BDCs, partial for 2). Allocation rules for missing lists are in `facilities.py` and `exposure.py`.
5. **Excel model (`excel/`).** `build_excel_model.py` writes a workbook whose prices, market caps, P/TBV and CET1 refresh live from Bloomberg (BDP), with static fallbacks.

## How to run

```
pip install -r ../requirements.txt
export SEC_USER_AGENT="Your Name your_email@example.com"

# 1. SEC data (public; about 30 minutes, 1-2 GB in data/sec/)
python sec/dl.py && python sec/batch.py && python sec/run_text.py
python sec/panel.py && python sec/html_na.py && python sec/panel.py && python sec/panel2.py

# 2. Bloomberg data (licensed: needs a terminal)
python excel/bloomberg_pull_bdcs.py      # writes BDC_bloomberg_pull.xlsx: open on the terminal, let it fill, save
python excel/bloomberg_pull_banks.py     # same for banks and market controls
python excel/bdc_pull_to_csv.py BDC_bloomberg_pull.xlsx
python excel/bank_pull_to_csv.py Bank_and_controls_pull.xlsx

# 3. Model, back-test, bank map, outputs
python model/model.py && python model/backtest.py && python model/bt2.py && python model/bt3.py
python bank_map/exposure.py
python export_outputs.py && python make_chart.py
python excel/build_excel_model.py        # optional: refreshable workbook in work/
```

`dividends.csv` (ticker, ex_date, amount, freq, type) and `banks_cds.csv` (bank, date, cds_5y_bp) also go in `data/bloomberg/`, from `DVD_HIST_ALL` and each bank's 5-year CDS ticker. The lender-list step (`bank_map/findex2.py`, `sig.py`, `lenders.py`) has already been run; its result is `bank_map/syndicates.json`.

## Outputs (`output/`)

| File | Contents |
|---|---|
| `stress_panel.csv` | The four stress measures for every filing (SEC data only) |
| `scorecard_2026-09-30.csv` | Q3 2026 ranking: P/NAV, markdowns, gap, stress score |
| `backtest_results.csv`, `backtest_quadrants.csv`, `backtest_robustness.csv` | Back-test tables |
| `bank_facilities.csv`, `bank_exposure.csv` | Facility map and bank-level exposure |
| `chart_backtest.png` | Chart above |

## Limitations

About 40 BDCs and 13–18 usable quarters, with overlapping horizons. Fair values and non-accruals are managers' own marks. SLRC, MSDL and BCIC do not tag PIK; a few quarters (mostly CCAP, Q1 2023–Q1 2025) have no loan-level data. Bank shares are estimates where lender lists are partial, and 18% of commitments have no identified lender. Full list in the memo.

## Data

SEC EDGAR (XBRL schedules of investments, filing text and credit-agreement exhibits) and the Bloomberg Terminal. Bloomberg data is licensed for individual use and is not included; `output/` holds derived results only.
