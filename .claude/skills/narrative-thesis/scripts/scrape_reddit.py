#!/usr/bin/env python3
"""
Scrape Reddit for a stock ticker using Apify, sorted by upvotes (top posts).
Runs two query sets — news and thesis — so Claude can populate all 3 report sections.

Usage:
  python3 scrape_reddit.py --ticker TSLA --company "Tesla" --cutoff 2025-10-20 --output .tmp/equity_TSLA_reddit.json
"""

import os
import sys
import json
import argparse
from datetime import datetime, date
from dotenv import load_dotenv
from apify_client import ApifyClient

load_dotenv()

ACTOR = "trudax/reddit-scraper-lite"
MAX_ITEMS_PER_BATCH = 40  # per batch call (2 calls total: news + thesis)

# Only keep posts from finance-relevant subreddits to avoid noise
FINANCIAL_SUBREDDITS = {
    "investing", "stocks", "wallstreetbets", "options", "finance",
    "securityanalysis", "valueinvesting", "stockmarket", "dividends",
    "personalfinance", "financialindependence", "economics", "business",
    "entrepreneurship", "trading", "robinhood", "thetagang", "spacs",
    "pennystocks", "etfs", "algotrading", "cryptocurrency", "teslamotors",
    "teslainvestorsclub", "electricvehicles", "tech", "technology",
}


def build_batches(ticker: str, company: str) -> list[dict]:
    """Return 2 batches: one news, one thesis. Each batch = one Apify actor call."""
    t = ticker.upper()
    c = company
    return [
        {
            "query_type": "news",
            "searches": [
                t,
                f"{c} stock",
                f"${t} earnings OR announcement OR acquisition OR CEO OR merger OR recall OR lawsuit",
            ],
        },
        {
            "query_type": "thesis",
            "searches": [
                f"{t} bull case",
                f"{t} bear case",
                f"{t} why buy OR why sell",
                f"{t} short thesis OR long thesis",
                f"{t} overvalued OR undervalued",
            ],
        },
    ]


def run_batch(client: ApifyClient, searches: list[str], query_type: str, max_items: int) -> list[dict]:
    """Run one batched Reddit actor call with multiple search terms."""
    run_input = {
        "searches": searches,
        "type": "posts",
        "sort": "top",
        "time": "year",
        "maxItems": max_items,
        "proxy": {"useApifyProxy": True},
    }
    try:
        run = client.actor(ACTOR).call(run_input=run_input)
    except Exception as e:
        print(f"  Actor error [{query_type}]: {e}", file=sys.stderr)
        return []

    if not run:
        print(f"  No run result [{query_type}]", file=sys.stderr)
        return []

    items = []
    for item in client.dataset(run["defaultDatasetId"]).iterate_items():
        items.append(item)
    return items


def parse_post(raw: dict, query_type: str) -> dict:
    """Normalise a raw Apify Reddit post into our output schema."""
    # created_utc may be a timestamp (int/float) or ISO string
    created_raw = raw.get("createdAt") or raw.get("created_utc") or ""
    if isinstance(created_raw, (int, float)):
        created_str = datetime.utcfromtimestamp(created_raw).strftime("%Y-%m-%d")
    elif isinstance(created_raw, str) and created_raw:
        # Trim to date portion
        created_str = created_raw[:10]
    else:
        created_str = ""

    # Top comments: Apify may return them as a list of dicts or strings
    raw_comments = raw.get("comments") or raw.get("topComments") or []
    top_comments = []
    for c in raw_comments[:3]:
        if isinstance(c, dict):
            top_comments.append(c.get("body") or c.get("text") or "")
        elif isinstance(c, str):
            top_comments.append(c)

    selftext = raw.get("selftext") or raw.get("body") or ""
    if len(selftext) > 1500:
        selftext = selftext[:1500] + "…"

    return {
        "query_type": query_type,
        "title": raw.get("title") or raw.get("heading") or "",
        "score": int(raw.get("score") or raw.get("upVotes") or 0),
        "url": raw.get("url") or raw.get("postUrl") or "",
        "subreddit": raw.get("subreddit") or raw.get("community") or "",
        "created_utc": created_str,
        "selftext": selftext,
        "num_comments": int(raw.get("numberOfComments") or raw.get("num_comments") or 0),
        "top_comments": top_comments,
    }


def is_within_cutoff(post: dict, cutoff: date) -> bool:
    """Return True if the post's date is on or after the cutoff."""
    d_str = post.get("created_utc", "")
    if not d_str:
        return True  # keep if unknown
    try:
        return datetime.strptime(d_str, "%Y-%m-%d").date() >= cutoff
    except ValueError:
        return True


def is_financial_subreddit(post: dict) -> bool:
    """Filter out off-topic subreddits (e.g. r/AITA, r/pics bleeding into searches)."""
    sub = post.get("subreddit", "").lower()
    if not sub:
        return True  # keep if unknown
    return sub in FINANCIAL_SUBREDDITS


def deduplicate(posts: list[dict]) -> list[dict]:
    """Remove duplicate URLs, keeping highest score."""
    seen: dict[str, dict] = {}
    for p in posts:
        url = p["url"]
        if url not in seen or p["score"] > seen[url]["score"]:
            seen[url] = p
    return list(seen.values())


def main():
    parser = argparse.ArgumentParser(description="Scrape Reddit for equity research via Apify")
    parser.add_argument("--ticker", required=True)
    parser.add_argument("--company", required=True)
    parser.add_argument("--cutoff", required=True, help="YYYY-MM-DD")
    parser.add_argument("--output", required=True, help="Output JSON file path")
    args = parser.parse_args()

    api_token = os.getenv("APIFY_API_TOKEN")
    if not api_token:
        print("Error: APIFY_API_TOKEN not set in .env", file=sys.stderr)
        sys.exit(1)

    cutoff_date = datetime.strptime(args.cutoff, "%Y-%m-%d").date()
    client = ApifyClient(api_token)
    batches = build_batches(args.ticker, args.company)

    all_posts: list[dict] = []
    for batch in batches:
        qt = batch["query_type"]
        print(f"Running {qt} batch ({len(batch['searches'])} searches in 1 actor call)...")
        raw_items = run_batch(client, batch["searches"], qt, MAX_ITEMS_PER_BATCH)
        print(f"  → {len(raw_items)} raw results")
        for raw in raw_items:
            post = parse_post(raw, qt)
            if is_within_cutoff(post, cutoff_date) and is_financial_subreddit(post):
                all_posts.append(post)

    # Deduplicate across all queries
    all_posts = deduplicate(all_posts)

    # Sort by score descending within each query_type
    news = sorted([p for p in all_posts if p["query_type"] == "news"], key=lambda x: x["score"], reverse=True)[:40]
    thesis = sorted([p for p in all_posts if p["query_type"] == "thesis"], key=lambda x: x["score"], reverse=True)[:40]
    final = news + thesis

    os.makedirs(os.path.dirname(args.output) if os.path.dirname(args.output) else ".", exist_ok=True)
    with open(args.output, "w") as f:
        json.dump(final, f, indent=2)

    print(f"\nSaved {len(final)} posts ({len(news)} news, {len(thesis)} thesis) → {args.output}")


if __name__ == "__main__":
    main()
