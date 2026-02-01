#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
Scrape ESPN SCNext 300 Boys recruiting rankings and export to CSV.
"""

import re
import sys
from pathlib import Path

import pandas as pd
import requests
from bs4 import BeautifulSoup

URL = "https://www.espn.com/college-sports/basketball/recruiting/rankings/scnext300boys"
OUT_CSV = Path("scnext300boys.csv")

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/122.0.0.0 Safari/537.36"
    ),
    "Accept-Language": "en-US,en;q=0.9",
}


def _clean_text(text: str) -> str:
    return re.sub(r"\s+", " ", text).strip()


def _parse_table(soup: BeautifulSoup) -> pd.DataFrame:
    """
    Parse the primary rankings table from the page.
    """
    table = soup.find("table")
    if not table:
        return pd.DataFrame()

    # Header
    header_cells = table.find_all("th")
    headers = [_clean_text(th.get_text()) for th in header_cells]

    rows = []
    for tr in table.find_all("tr"):
        tds = tr.find_all("td")
        if not tds:
            continue
        row = [_clean_text(td.get_text()) for td in tds]
        rows.append(row)

    if not rows:
        return pd.DataFrame()

    # Align headers if ESPN adds extra columns
    if headers and len(headers) == len(rows[0]):
        df = pd.DataFrame(rows, columns=headers)
    else:
        df = pd.DataFrame(rows)

    return df


def _parse_cards(soup: BeautifulSoup) -> pd.DataFrame:
    """
    Fallback: parse card-style items if table is not available.
    """
    items = soup.select("article, div")
    data = []

    for item in items:
        text = _clean_text(item.get_text(" "))
        if not text:
            continue
        # Heuristic: look for lines with rank + name + position/college
        if re.search(r"\b\d{1,3}\b", text) and re.search(r"\b(G|F|C)\b", text):
            data.append({"raw": text})

    return pd.DataFrame(data)


def fetch_html() -> str:
    resp = requests.get(URL, headers=HEADERS, timeout=30)
    resp.raise_for_status()
    return resp.text


def main() -> int:
    try:
        html = fetch_html()
    except Exception as exc:
        print(f"ERROR: Failed to fetch page: {exc}")
        return 1

    soup = BeautifulSoup(html, "lxml")

    df = _parse_table(soup)
    if df.empty:
        df = _parse_cards(soup)

    if df.empty:
        print("ERROR: No data parsed. The page might be dynamic or blocked.")
        return 2

    df.to_csv(OUT_CSV, index=False, encoding="utf-8-sig")
    print(f"OK: Saved {len(df)} rows to {OUT_CSV.resolve()}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
