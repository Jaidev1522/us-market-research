# AI disclosure

This repository was built with help from **Claude**, an AI assistant made by Anthropic. I want to be clear about who did what.

## What the AI did

- Wrote most of the Python code in this repository, and helped debug it.
- Helped fix methodology issues, for example the buyback benchmark, the beta adjustment in the tariff score, and the treatment of two bank-news FOMC days.
- Helped check results for errors and found several of its own (a sign error in the tariff score and two biased buyback benchmarks), which were fixed before the results were final.
- Ran the analyses and robustness checks, made the charts, and drafted the memos from the results.

## What I did

- Chose the projects and the research questions, and required that they focus on US markets.
- Ran the SEC data collection myself (in Google Colab) and pulled all the Bloomberg Terminal data for the AI debt project: bond descriptions, repayment schedules, debt maturity profiles, spread histories and research notes. For the private credit project I screened the BDC universe and pulled all BDC, bank and market data on the terminal, and checked parsed results against the filings.
- Reviewed the outputs, questioned the results, and asked for changes where they did not make sense to me.
- Reviewed and edited every memo before publishing it, and I take responsibility for its conclusions.

## How to read this

Treat the code, the analysis and the memo drafts as AI-assisted. The questions, the data collection, the checks and the final sign-off on every memo are mine, and I can walk through how every number in the memos was produced. If you find a mistake, please open an issue.
