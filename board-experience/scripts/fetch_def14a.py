#!/usr/bin/env python3
"""
Fetch the most recent DEF 14A (proxy statement) filing from SEC EDGAR for a given company.

Usage:
    python fetch_def14a.py --company "Apple Inc."
    python fetch_def14a.py --company "AAPL"

The script:
1. Resolves the company name or ticker to a CIK (Central Index Key) via EDGAR
2. Finds the most recent DEF 14A filing
3. Downloads it and extracts readable text
4. Outputs the text to stdout

SEC EDGAR requires a User-Agent header with contact info. Set the environment variable
SEC_EDGAR_USER_AGENT to something like "YourName your@email.com" or the script will
use a default placeholder.

Note: SEC EDGAR has a rate limit of 10 requests per second. This script adds small
delays between requests to stay well within that limit.
"""

import argparse
import json
import re
import sys
import time
import urllib.request
import urllib.parse
from html.parser import HTMLParser


# SEC EDGAR requires a descriptive User-Agent
DEFAULT_USER_AGENT = "BoardExperienceSkill lkorwin@gmail.com"


def get_user_agent():
    import os
    return os.environ.get("SEC_EDGAR_USER_AGENT", DEFAULT_USER_AGENT)


def make_request(url, accept="application/json"):
    """Make a request to SEC EDGAR with proper headers and rate limiting."""
    headers = {
        "User-Agent": get_user_agent(),
        "Accept-Encoding": "gzip, deflate",
    }
    if accept:
        headers["Accept"] = accept

    req = urllib.request.Request(url, headers=headers)
    time.sleep(0.15)  # Stay well under 10 req/s rate limit

    try:
        import gzip
        with urllib.request.urlopen(req, timeout=30) as resp:
            data = resp.read()
            if resp.headers.get("Content-Encoding") == "gzip":
                data = gzip.decompress(data)
            return data
    except urllib.error.HTTPError as e:
        print(f"HTTP Error {e.code}: {e.reason} for URL: {url}", file=sys.stderr)
        sys.exit(1)


def resolve_cik(company_query):
    """Resolve a company name or ticker to a CIK number using EDGAR's company search."""
    # First try the company tickers JSON (good for ticker lookups)
    url = "https://www.sec.gov/files/company_tickers.json"
    data = make_request(url)
    tickers = json.loads(data)

    query_upper = company_query.upper().strip()

    # Try exact ticker match first
    for entry in tickers.values():
        if entry.get("ticker", "").upper() == query_upper:
            cik = str(entry["cik_str"])
            print(f"Found CIK {cik} for ticker {entry['ticker']} ({entry['title']})",
                  file=sys.stderr)
            return cik

    # Try company name substring match
    query_lower = company_query.lower().strip()
    matches = []
    for entry in tickers.values():
        if query_lower in entry.get("title", "").lower():
            matches.append(entry)

    if len(matches) == 1:
        cik = str(matches[0]["cik_str"])
        print(f"Found CIK {cik} for {matches[0]['title']} ({matches[0]['ticker']})",
              file=sys.stderr)
        return cik
    elif len(matches) > 1:
        print(f"Multiple matches found for '{company_query}':", file=sys.stderr)
        for m in matches[:10]:
            print(f"  {m['ticker']:10s} {m['title']} (CIK: {m['cik_str']})",
                  file=sys.stderr)
        print(f"Using first match: {matches[0]['title']}", file=sys.stderr)
        return str(matches[0]["cik_str"])

    print(f"Could not find CIK for '{company_query}'", file=sys.stderr)
    sys.exit(1)


def find_def14a_filing(cik):
    """Find the most recent DEF 14A filing for a given CIK."""
    # Pad CIK to 10 digits as EDGAR expects
    cik_padded = cik.zfill(10)

    url = (f"https://efts.sec.gov/LATEST/search-index?"
           f"q=%22DEF+14A%22&dateRange=custom&startdt=2020-01-01"
           f"&forms=DEF+14A&from=0&size=5")

    # Use the submissions endpoint instead — more reliable
    url = f"https://data.sec.gov/submissions/CIK{cik_padded}.json"
    data = make_request(url)
    submissions = json.loads(data)

    company_name = submissions.get("name", "Unknown")
    print(f"Company: {company_name}", file=sys.stderr)

    recent = submissions.get("filings", {}).get("recent", {})
    forms = recent.get("form", [])
    accession_numbers = recent.get("accessionNumber", [])
    filing_dates = recent.get("filingDate", [])
    primary_docs = recent.get("primaryDocument", [])

    # Find the most recent DEF 14A
    for i, form in enumerate(forms):
        if form == "DEF 14A":
            accession = accession_numbers[i].replace("-", "")
            filing_date = filing_dates[i]
            primary_doc = primary_docs[i]

            doc_url = (f"https://www.sec.gov/Archives/edgar/data/"
                       f"{cik}/{accession}/{primary_doc}")

            print(f"Found DEF 14A filed {filing_date}", file=sys.stderr)
            print(f"URL: {doc_url}", file=sys.stderr)

            return {
                "url": doc_url,
                "filing_date": filing_date,
                "accession": accession_numbers[i],
                "company": company_name,
                "primary_doc": primary_doc,
            }

    # Check older filings if not in recent
    older_files = submissions.get("filings", {}).get("files", [])
    for file_ref in older_files:
        file_url = f"https://data.sec.gov/submissions/{file_ref['name']}"
        file_data = make_request(file_url)
        older = json.loads(file_data)

        forms = older.get("form", [])
        for i, form in enumerate(forms):
            if form == "DEF 14A":
                accession = older["accessionNumber"][i].replace("-", "")
                filing_date = older["filingDate"][i]
                primary_doc = older["primaryDocument"][i]

                doc_url = (f"https://www.sec.gov/Archives/edgar/data/"
                           f"{cik}/{accession}/{primary_doc}")

                print(f"Found DEF 14A filed {filing_date}", file=sys.stderr)
                print(f"URL: {doc_url}", file=sys.stderr)

                return {
                    "url": doc_url,
                    "filing_date": filing_date,
                    "accession": older["accessionNumber"][i],
                    "company": company_name,
                    "primary_doc": primary_doc,
                }

    print(f"No DEF 14A filing found for CIK {cik}", file=sys.stderr)
    sys.exit(1)


class HTMLTextExtractor(HTMLParser):
    """Extract readable text from HTML, stripping tags and collapsing whitespace."""

    def __init__(self):
        super().__init__()
        self.result = []
        self.skip_tags = {"script", "style", "head"}
        self.current_skip = 0

    def handle_starttag(self, tag, attrs):
        if tag.lower() in self.skip_tags:
            self.current_skip += 1
        if tag.lower() in ("br", "p", "div", "tr", "li", "h1", "h2", "h3", "h4"):
            self.result.append("\n")

    def handle_endtag(self, tag):
        if tag.lower() in self.skip_tags:
            self.current_skip -= 1
        if tag.lower() in ("p", "div", "tr", "table", "h1", "h2", "h3", "h4"):
            self.result.append("\n")

    def handle_data(self, data):
        if self.current_skip <= 0:
            self.result.append(data)

    def get_text(self):
        text = "".join(self.result)
        # Collapse excessive whitespace while preserving paragraph breaks
        text = re.sub(r'[ \t]+', ' ', text)
        text = re.sub(r'\n{3,}', '\n\n', text)
        return text.strip()


def extract_text_from_html(html_bytes):
    """Extract text from an HTML document."""
    # Try to detect encoding
    html_str = html_bytes.decode("utf-8", errors="replace")

    extractor = HTMLTextExtractor()
    extractor.feed(html_str)
    return extractor.get_text()


def fetch_and_extract(filing_info):
    """Download the filing and extract text."""
    url = filing_info["url"]

    print(f"Downloading filing from {url}...", file=sys.stderr)
    content = make_request(url, accept="text/html")

    if filing_info["primary_doc"].lower().endswith(".htm") or \
       filing_info["primary_doc"].lower().endswith(".html"):
        text = extract_text_from_html(content)
    else:
        # For .txt files or others
        text = content.decode("utf-8", errors="replace")

    return text


def main():
    parser = argparse.ArgumentParser(
        description="Fetch the most recent DEF 14A proxy filing from SEC EDGAR"
    )
    parser.add_argument(
        "--company", required=True,
        help="Company name or ticker symbol (e.g., 'Apple Inc.' or 'AAPL')"
    )
    parser.add_argument(
        "--output", default=None,
        help="Output file path (default: stdout)"
    )
    args = parser.parse_args()

    # Resolve company to CIK
    cik = resolve_cik(args.company)

    # Find the most recent DEF 14A
    filing_info = find_def14a_filing(cik)

    # Download and extract text
    text = fetch_and_extract(filing_info)

    # Prepend metadata
    header = (
        f"=== DEF 14A Proxy Statement ===\n"
        f"Company: {filing_info['company']}\n"
        f"Filing Date: {filing_info['filing_date']}\n"
        f"Accession Number: {filing_info['accession']}\n"
        f"Source URL: {filing_info['url']}\n"
        f"{'=' * 40}\n\n"
    )

    output = header + text

    if args.output:
        import os
        os.makedirs(os.path.dirname(os.path.abspath(args.output)), exist_ok=True)
        with open(args.output, "w", encoding="utf-8") as f:
            f.write(output)
        print(f"Saved to {args.output}", file=sys.stderr)
    else:
        print(output)


if __name__ == "__main__":
    main()
