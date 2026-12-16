# AI data center debt: does the debt outlast the deal?

**Status: finished. Data updated to 16 Dec 2026.**

## Question

AI infrastructure is increasingly financed with long-dated debt, while the chips inside data centers may be economically obsolete within a few years. This project tests that widely debated risk on actual instruments instead of in the abstract:

- **Meta's Hyperion bond** (Beignet Investor LLC 6.581% 2049, $27.3bn, A+): how much debt is still owed when Meta's initial 4-year lease can end
- **CoreWeave** ($41.2bn of debt across 25 issues, as of 16 Dec 2026): how much matures in 2030-32, and how much is unsecured bonds that must be refinanced rather than paid down by customer contracts
- **Market pricing:** spreads on the Hyperion bond and CoreWeave 9.75% 2031, and Oracle's 5-year credit default swap

## Data

All inputs come from the Bloomberg Terminal (DES, DDIS, GP, CDSW) and Bloomberg Intelligence. Bloomberg data is licensed for individual use, so it is **not included** in this repository.

To reproduce the charts with your own Bloomberg access, export these files into `data/`:

| File | Columns | Bloomberg source |
|---|---|---|
| `beignet_hyperion_factor_yearend.csv` | `date, principal_factor, note` | DES, Schedules (Factor Hist) for RPLDCI 6.581 05/30/49 |
| `beignet_hyperion_gspread_daily.csv` | `date, g_spread_bp, note` | GP, BB Bid G-Spread |
| `coreweave_9.75_2031_gspread_weekly.csv` | `date, g_spread_bp, note` | GP, BB Bid G-Spread for CRWV 9.75 10/01/31 |
| `oracle_cds5y_weekly.csv` | `date, cds_5y_bp` | GP for ORCLCP CDS USD SR 5Y D14 |

Then run `python make_charts.py`; the charts are written to `charts/`. CoreWeave's maturity totals by year (from DDIS) are entered directly in the script.
