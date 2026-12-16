# US Market Research Projects

Five research projects on US equity and credit markets by **Jaidev Singh Parhar** (Economics, Purdue University). Each one asks a single question, answers it with data, and ends in a short memo that makes a call.

Portfolio site: [jaidevsinghparhar.netlify.app](https://jaidevsinghparhar.netlify.app)

> **AI disclosure:** the code in this repository was written with help from Claude, an AI assistant made by Anthropic. See [AI_DISCLOSURE.md](AI_DISCLOSURE.md) for what the AI did and what I did.

| Project | Question | Headline finding | Memo |
|---|---|---|---|
| Fed-day event study | Which sectors carry the risk when the Fed surprises? | Regional banks fall 1.9% per 10bp hawkish surprise, about 2x the S&P 500 | [PDF](memos/Fed_Day_memo_Jaidev_Parhar.pdf) |
| Tariff exposure screen | Did the market punish the right tariff losers in 2025? | China exposure predicted losses (t = 4.6); over-punished stocks later beat the S&P 500 by a median 12% (10% in a stricter check) | [PDF](memos/Tariff_memo_Jaidev_Parhar.pdf) |
| Buyback timing | Do companies buy back their stock cheap? | Across $7.0tn of buybacks, the median company paid 1.5% more than a rules-based buyer | [PDF](memos/Buyback_memo_Jaidev_Parhar.pdf) |
| AI data center debt | Does AI infrastructure debt outlast the contracts and chips behind it? | 92% of Meta's $27.3bn Hyperion bond is still owed at end-2033; half of CoreWeave's $41.2bn is bullet bonds due 2030–33 | [PDF](memos/AI_Debt_memo_Jaidev_Parhar.pdf) |
| Private credit stress monitor | Is the market pricing more credit damage into BDCs than their loan books support? | Filings predict NAV cuts (57% vs 19% for the most vs least stressed); the market discount predicts 13-point rebounds instead | [PDF](memos/Private_Credit_memo_Jaidev_Parhar.pdf) |

## Repository layout

```
common.py                 shared data helpers (Yahoo Finance, FRED, SEC EDGAR, Wikipedia)
fed_day_study.py          project 1  -> output_fed/
tariff_screen.py          project 2  -> output_tariff/
tariff_exposure_text.py   project 2  -> exposure_text.csv (10-K text mining)
tariff_robustness.py      project 2  robustness check (score from sell-off days only)
buyback_timing.py         project 3  -> output_buyback/
ai_debt/                  project 4  (Bloomberg-based; data not included, see its README)
private_credit/           project 5  (SEC + Bloomberg; see its README)
memos/                    finished memos (PDF)
```

## How to run projects 1-3

All data for these three is free and public.

```
pip install -r requirements.txt
export SEC_USER_AGENT="Your Name your_email@example.com"   # SEC blocks requests without a contact
```

| Command | Time | Output |
|---|---|---|
| `python fed_day_study.py` | ~1 min | `output_fed/` |
| `python tariff_screen.py` | ~2 min | `output_tariff/` (market reaction scores) |
| `python tariff_exposure_text.py`, then `python tariff_screen.py` again | ~8 min | `exposure_text.csv`, then the exposure test and mispricing ranking |
| `python tariff_robustness.py` | seconds | robustness check printed to screen |
| `python buyback_timing.py` | ~5 min | `output_buyback/` |

The Fed study uses FRED's 2-year Treasury yield when FRED is reachable and otherwise falls back to 2-year T-note futures (`ZT=F`), which is what the published results use. Results will shift slightly if you rerun later, because prices and index membership change.

## Method notes

**Fed-day event study.** 38 FOMC decisions, 2022-2026. The surprise is the decision-day move in 2-year Treasury futures. Sector ETF returns are regressed on the surprise with heteroskedasticity-robust (HC1) standard errors, both raw and net of each sector's market beta. Two decisions dominated by bank-specific news (SVB, March 2023; NYCB, January 2024) are excluded, with full-sample results reported in `output_fed/robustness_full_sample.csv`.

**Tariff exposure screen.** A Tariff Sensitivity Score combines beta-adjusted returns over four 2025 tariff events (two shocks, two relief rallies). Exposure comes from each company's last 10-K filed before the tariffs, scored by mentions of China, tariffs, Mexico/Canada, imports and supply chains per 10,000 words. The score is regressed on exposure within sectors; the residual measures punishment beyond exposure, and returns since the April 2025 low are compared across its quintiles.

**Buyback timing.** Annual buybacks and operating cash flow from SEC XBRL company facts, FY2015-2026. Each company's average purchase price is compared with a benchmark that spends the same total dollars in proportion to operating cash flow. Two simpler benchmarks were tested and rejected because they biased results (described in the memo).

## Limitations

Each memo has its own limitations section. In short: small event samples, daily rather than intraday data, keyword counts that measure disclosure rather than dollars at risk, and annual buyback data that cannot see timing within a year. Current S&P 500 members only, so there is survivorship bias.

## Data sources

Yahoo Finance (via `yfinance`), FRED, SEC EDGAR (10-K text and XBRL company facts), Wikipedia (S&P 500 list), and the Bloomberg Terminal for projects 4 and 5. Bloomberg data is licensed for individual use and is not redistributed here.

## License

Code: MIT (see [LICENSE](LICENSE)). Memos and charts: copyright Jaidev Singh Parhar; please ask before reusing them.
