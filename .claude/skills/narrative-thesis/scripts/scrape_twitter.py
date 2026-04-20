#!/usr/bin/env python3
"""
Scrape Twitter/X for a stock ticker using Apify, sorted by engagement (likes + retweets).
Runs two query sets — news and thesis — so Claude can populate all 3 report sections.

Usage:
  python3 scrape_twitter.py --ticker TSLA --company "Tesla" --cutoff 2025-10-20 --output .tmp/equity_TSLA_twitter.json
"""

import os
import sys
import json
import argparse
from datetime import datetime, date
from dotenv import load_dotenv
from apify_client import ApifyClient

load_dotenv()

ACTOR = "apidojo/tweet-scraper"
MAX_ITEMS_PER_BATCH = 60  # per batch call (2 calls total: news + thesis)


def build_batches(ticker: str, company: str, cutoff: date) -> list[dict]:
    """Return 2 batches: news and thesis. Each = one Apify actor call."""
    t = ticker.upper()
    c = company
    since = cutoff.strftime("%Y-%m-%d")

    def with_date(terms: list[str]) -> list[str]:
        return [f"{s} since:{since} lang:en" for s in terms]

    return [
        {
            "query_type": "news",
            "searches": with_date([
                f"${t}",
                f"{c} news",
                f"{c} announcement OR earnings OR acquisition OR CEO OR merger",
            ]),
        },
        {
            "query_type": "thesis",
            "searches": with_date([
                f"${t} bull",
                f"${t} bear",
                f"${t} long thesis OR short thesis",
                f"${t} buy reason OR sell reason",
                f"${t} overvalued OR undervalued",
            ]),
        },
    ]


def run_batch(client: ApifyClient, searches: list[str], query_type: str, max_items: int) -> list[dict]:
    """Run one batched Twitter actor call with multiple search terms."""
    run_input = {
        "searchTerms": searches,
        "maxItems": max_items,
        "queryType": "Top",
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


def parse_tweet(raw: dict, query_type: str) -> dict:
    """Normalise a raw Apify tweet into our output schema."""
    created_raw = raw.get("createdAt") or raw.get("created_at") or ""
    if isinstance(created_raw, str) and created_raw:
        created_str = created_raw[:10]
    else:
        created_str = ""

    likes = int(raw.get("likeCount") or raw.get("likes") or raw.get("favorite_count") or 0)
    retweets = int(raw.get("retweetCount") or raw.get("retweets") or raw.get("retweet_count") or 0)
    engagement = likes + retweets

    author = raw.get("author") or {}
    if isinstance(author, dict):
        handle = author.get("userName") or author.get("screen_name") or ""
        followers = int(author.get("followers") or author.get("followersCount") or 0)
    else:
        handle = str(author)
        followers = 0

    url = raw.get("url") or raw.get("tweetUrl") or ""
    if not url:
        tweet_id = raw.get("id") or raw.get("id_str") or ""
        if tweet_id and handle:
            url = f"https://x.com/{handle}/status/{tweet_id}"

    text = raw.get("text") or raw.get("full_text") or ""

    return {
        "query_type": query_type,
        "text": text,
        "likes": likes,
        "retweets": retweets,
        "engagement": engagement,
        "author": f"@{handle}" if handle and not handle.startswith("@") else handle,
        "author_followers": followers,
        "url": url,
        "created_at": created_str,
    }


def is_within_cutoff(tweet: dict, cutoff: date) -> bool:
    d_str = tweet.get("created_at", "")
    if not d_str:
        return True
    try:
        return datetime.strptime(d_str, "%Y-%m-%d").date() >= cutoff
    except ValueError:
        return True


def deduplicate(tweets: list[dict]) -> list[dict]:
    """Remove duplicate URLs, keeping highest engagement."""
    seen: dict[str, dict] = {}
    for t in tweets:
        url = t["url"]
        if url not in seen or t["engagement"] > seen[url]["engagement"]:
            seen[url] = t
    return list(seen.values())


def main():
    parser = argparse.ArgumentParser(description="Scrape Twitter/X for equity research via Apify")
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
    batches = build_batches(args.ticker, args.company, cutoff_date)

    all_tweets: list[dict] = []
    for batch in batches:
        qt = batch["query_type"]
        print(f"Running {qt} batch ({len(batch['searches'])} searches in 1 actor call)...")
        raw_items = run_batch(client, batch["searches"], qt, MAX_ITEMS_PER_BATCH)
        print(f"  → {len(raw_items)} raw results")
        for raw in raw_items:
            tweet = parse_tweet(raw, qt)
            if is_within_cutoff(tweet, cutoff_date):
                all_tweets.append(tweet)

    all_tweets = deduplicate(all_tweets)

    # Sort by engagement descending within each query_type
    news = sorted([t for t in all_tweets if t["query_type"] == "news"], key=lambda x: x["engagement"], reverse=True)[:40]
    thesis = sorted([t for t in all_tweets if t["query_type"] == "thesis"], key=lambda x: x["engagement"], reverse=True)[:40]
    final = news + thesis

    os.makedirs(os.path.dirname(args.output) if os.path.dirname(args.output) else ".", exist_ok=True)
    with open(args.output, "w") as f:
        json.dump(final, f, indent=2)

    print(f"\nSaved {len(final)} tweets ({len(news)} news, {len(thesis)} thesis) → {args.output}")


if __name__ == "__main__":
    main()
