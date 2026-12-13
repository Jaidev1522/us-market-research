# Written with AI assistance (Claude, Anthropic). See AI_DISCLOSURE.md.
"""Shared data helpers for the three projects (all free sources)."""
import io
import os
import time

import pandas as pd
import requests

# SEC requires a real contact in the User-Agent. Put your own email here.
SEC_USER_AGENT = os.environ.get("SEC_USER_AGENT", "Your Name your_email@example.com")
BROWSER_UA = {"User-Agent": "Mozilla/5.0 (research script)"}


def fred_series(series_id: str) -> pd.Series:
    """Daily series from FRED as a float Series indexed by date (no API key needed)."""
    url = f"https://fred.stlouisfed.org/graph/fredgraph.csv?id={series_id}"
    r = requests.get(url, headers=BROWSER_UA, timeout=(5, 15))
    r.raise_for_status()
    df = pd.read_csv(io.StringIO(r.text))
    df.columns = ["date", series_id]
    df["date"] = pd.to_datetime(df["date"])
    df[series_id] = pd.to_numeric(df[series_id], errors="coerce")
    return df.set_index("date")[series_id].dropna()


def prices(tickers, start, end=None, adjusted=True) -> pd.DataFrame:
    """Daily closes from Yahoo Finance. adjusted=True -> total-return (split+dividend) prices."""
    import yfinance as yf
    data = yf.download(list(tickers), start=start, end=end, auto_adjust=adjusted,
                       progress=False, threads=True)
    px = data["Close"]
    if isinstance(px, pd.Series):
        px = px.to_frame(tickers[0])
    return px.dropna(how="all", axis=1)


def sp500_constituents() -> pd.DataFrame:
    """Current S&P 500 list (ticker, name, sector) from Wikipedia."""
    url = "https://en.wikipedia.org/wiki/List_of_S%26P_500_companies"
    r = requests.get(url, headers=BROWSER_UA, timeout=30)
    r.raise_for_status()
    df = pd.read_html(io.StringIO(r.text))[0]
    df = df.rename(columns={"Symbol": "ticker", "Security": "name", "GICS Sector": "sector", "CIK": "cik"})
    df["ticker"] = df["ticker"].str.replace(".", "-", regex=False)  # BRK.B -> BRK-B for Yahoo
    return df[["ticker", "name", "sector", "cik"]]


def sec_get(url: str) -> dict:
    """GET a JSON endpoint from SEC EDGAR, respecting their 10 req/sec limit."""
    time.sleep(0.12)
    r = requests.get(url, headers={"User-Agent": SEC_USER_AGENT}, timeout=30)
    r.raise_for_status()
    return r.json()
