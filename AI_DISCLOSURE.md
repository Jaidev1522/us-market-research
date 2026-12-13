# AI disclosure

This repository was built with help from **Claude**, an AI assistant made by Anthropic. I want to be clear about who did what.

## What the AI did

- Wrote most of the Python code in this repository, and helped debug it.
- Helped fix methodology issues, for example the buyback benchmark, the beta adjustment in the tariff score, and the treatment of two bank-news FOMC days.
- Helped check results for errors and found several of its own (a sign error in the tariff score and two biased buyback benchmarks), which were fixed before the results were final.

## What I did

- Chose the projects and the research questions, and required that they focus on US markets.
- Ran the SEC data collection myself (in Google Colab) and pulled all the Bloomberg Terminal data for the AI debt project: bond descriptions, repayment schedules, debt maturity profiles, spread histories and research notes.
- Reviewed the outputs, questioned the results, and asked for changes where they did not make sense to me.
- Drafted and reviewed each memo before publishing it, and I take responsibility for its conclusions.

## How to read this

Treat the code as AI-assisted. The questions, the data collection and the judgments in the memos are mine, and I can walk through every number in them. If you find a mistake, please open an issue.
