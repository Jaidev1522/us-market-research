# Written with AI assistance (Claude, Anthropic). See AI_DISCLOSURE.md.
"""
PROJECT 2, step 2 - Pre-tariff exposure from 10-K text (automated, all S&P 500)

For every company, takes the 10-K filed BEFORE Liberation Day (Jul 2024 - Mar 2025, i.e.
FY2024) and measures how much it talks about tariffs, China, Mexico/Canada and imports,
per 10,000 words. Because the filings predate the shock, this is a genuine ex-ante
exposure measure - the test is whether the market's April 2025 reaction lined up with it.

Run:  python tariff_exposure_text.py      (~5-8 min; needs www.sec.gov + data.sec.gov)
      then rerun python tariff_screen.py  (it picks up exposure_text.csv automatically)
"""
import re
import time

import pandas as pd
import requests

from common import SEC_USER_AGENT, sec_get, sp500_constituents

OUT_FILE = "exposure_text.csv"
WINDOW = ("2024-07-01", "2025-04-01")   # filed before the April 2 2025 announcement
TERMS = {
    "tariff": r"\btariffs?\b",
    "china": r"\b(china|chinese|prc)\b",
    "mexico_canada": r"\b(mexico|mexican|canada|canadian)\b",
    "import": r"\b(imports?|imported|importing)\b",
    "supply_chain": r"\bsupply chains?\b",
}


def pre_shock_10k(cik: int):
    sub = sec_get(f"https://data.sec.gov/submissions/CIK{cik:010d}.json")
    r = pd.DataFrame(sub["filings"]["recent"])
    r = r[(r["form"] == "10-K") & (r["filingDate"] >= WINDOW[0]) & (r["filingDate"] < WINDOW[1])]
    if r.empty:
        return None
    row = r.sort_values("filingDate").iloc[-1]
    acc = row["accessionNumber"].replace("-", "")
    return row["filingDate"], f"https://www.sec.gov/Archives/edgar/data/{cik}/{acc}/{row['primaryDocument']}"


def text_of(url: str) -> str:
    time.sleep(0.12)
    html = requests.get(url, headers={"User-Agent": SEC_USER_AGENT}, timeout=60).text
    html = re.sub(r"(?is)<(script|style).*?</\1>", " ", html)
    html = re.sub(r"(?s)<ix:header>.*?</ix:header>", " ", html)   # drop inline-XBRL metadata
    txt = re.sub(r"<[^>]+>", " ", html)
    txt = re.sub(r"&[#\w]+;", " ", txt)
    return re.sub(r"\s+", " ", txt).lower()


def main():
    uni = sp500_constituents()
    rows = []
    for i, (t, name, sector, cik) in enumerate(uni.itertuples(index=False), 1):
        try:
            hit = pre_shock_10k(int(cik))
            if not hit:
                continue
            filed, url = hit
            txt = text_of(url)
            n_words = len(txt.split())
            row = {"ticker": t, "name": name, "sector": sector, "filed": filed, "words": n_words}
            for k, pat in TERMS.items():
                row[f"{k}_per10k"] = len(re.findall(pat, txt)) / n_words * 1e4
            rows.append(row)
        except Exception as exc:  # noqa: BLE001
            print(f"  skip {t}: {exc}")
        if i % 50 == 0:
            print(f"  {i}/{len(uni)} done")
    pd.DataFrame(rows).set_index("ticker").to_csv(OUT_FILE)
    print(f"Saved {OUT_FILE} ({len(rows)} companies). Now rerun: python tariff_screen.py")


if __name__ == "__main__":
    main()
