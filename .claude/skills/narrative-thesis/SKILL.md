---
name: narrative-thesis
description: Build a narrative thesis on a stock by scraping Reddit and Twitter/X for the past 6 months, then synthesize a 3-section report: top news by readership, bull theses, and bear theses. Trigger when user asks for a narrative thesis, equity research, stock analysis, bull/bear case, or sentiment on a ticker or company name.
allowed-tools: Bash, Read, Write
---

# Equity Research Skill

## Goal
Given a stock ticker or company name, scrape Reddit (sorted by upvotes) and Twitter/X (sorted by likes+retweets) for the past 6 months, then synthesize a structured report with three sections: major news, bull theses, and bear theses.

**Disclaimer**: This report is based on Reddit and Twitter/X user sentiment only. It is NOT financial advice. Always do your own research.

## Prerequisites
`.env` at the workspace root (`AI Tools Development/.env`) must contain:
```
APIFY_API_TOKEN=...
```

## Input Parsing

1. Accept either a ticker (`TSLA`) or company name (`Tesla`). Resolve to **both** ticker and full company name before proceeding.
   - If only a name is given, infer the standard ticker (e.g. "Tesla" → "TSLA", "Apple" → "AAPL").
   - If ambiguous, ask the user to clarify.

2. Compute the 6-month cutoff date:
```bash
python3 -c "from datetime import date, timedelta; print((date.today() - timedelta(days=182)).strftime('%Y-%m-%d'))"
```

3. Create the `.tmp/` directory if it doesn't exist:
```bash
mkdir -p .tmp
```

## Step 1 — Scrape Reddit and Twitter in parallel

Run both scripts simultaneously using shell background jobs:

```bash
cd "/Users/xjz/Desktop/AI Tools Development" && \
source .env 2>/dev/null || true && \
python3 .claude/skills/narrative-thesis/scripts/scrape_reddit.py \
  --ticker {TICKER} \
  --company "{COMPANY}" \
  --cutoff {CUTOFF_DATE} \
  --output .tmp/equity_{TICKER}_reddit.json \
  > .tmp/equity_{TICKER}_reddit.log 2>&1 &

cd "/Users/xjz/Desktop/AI Tools Development" && \
python3 .claude/skills/narrative-thesis/scripts/scrape_twitter.py \
  --ticker {TICKER} \
  --company "{COMPANY}" \
  --cutoff {CUTOFF_DATE} \
  --output .tmp/equity_{TICKER}_twitter.json \
  > .tmp/equity_{TICKER}_twitter.log 2>&1 &

wait
echo "Both scrapers done."
```

If a scraper fails, read its `.log` file to diagnose, fix the issue, and rerun.

## Step 2 — Read scraped data

Read both output files:
- `.tmp/equity_{TICKER}_reddit.json`
- `.tmp/equity_{TICKER}_twitter.json`

Each item has a `query_type` field: `"news"` or `"thesis"`.

Reddit items have: `title`, `score` (upvotes), `url`, `subreddit`, `created_utc`, `selftext`, `num_comments`, `top_comments`

Twitter items have: `text`, `likes`, `retweets`, `engagement` (likes+retweets), `author`, `author_followers`, `url`, `created_at`

## Step 3 — Synthesize the report

Write the full report inline using this exact structure:

---

# Equity Research: {COMPANY} ({TICKER})
*Sources: Reddit + Twitter/X | Past 6 months | {TODAY_DATE}*

---

## 📰 Major News (Top 5 by Readership)

For each news item (from `query_type: "news"` items, ranked by `score` or `engagement`):

**{N}. {Headline}**
- **Date**: {date}
- **Source**: [{platform} — {subreddit or @author}]({url})
- **Summary**: {2-sentence description of what happened}
- **Fundamental Impact**: {Bullish / Bearish / Neutral} — {one-line reason e.g. "expands TAM", "margin pressure", "regulatory risk"}

---

## 🐂 Bull Theses

Cluster recurring *positive* arguments from `query_type: "thesis"` items across both Reddit and Twitter. For each:

**{N}. {Thesis Title}**
{2-3 sentence explanation with specifics — numbers, dates, product names where found}
*Frequency: {Very common / Common / Occasionally mentioned}*

---

## 🐻 Bear Theses

Same structure, clustering *negative* arguments from `query_type: "thesis"` items.

**{N}. {Thesis Title}**
{2-3 sentence explanation with specifics}
*Frequency: {Very common / Common / Occasionally mentioned}*

---

*⚠️ Disclaimer: This report is based entirely on Reddit and Twitter/X user-generated content. It reflects retail investor sentiment, not professional analysis. This is NOT financial advice. Always do your own due diligence.*

---

## Step 4 — Save report (optional)

Optionally write the report to `.tmp/equity_{TICKER}_report.md` for reference.

## Error Handling

- **Empty JSON file**: The scraper may return 0 results if the Apify actor finds nothing. Read the `.log` file to check. Try running with a more common ticker first (e.g. TSLA, AAPL) to verify the setup works.
- **Missing `query_type` field**: Treat items without this field as `"news"` type.
- **Sparse data** (< 5 items total): Note in the report that data is limited and results may not be representative.
- **Actor not found**: Check the Apify actor slug in the script — slugs can change. Verify at apify.com/store.

## Learnings
- **Reddit subreddit filter required**: Without filtering by `FINANCIAL_SUBREDDITS`, searches like "TSLA bull case" return off-topic posts (r/AITA, r/pics, etc.). The `is_financial_subreddit()` filter in `scrape_reddit.py` fixes this.
- **Twitter `since` parameter**: `apidojo/tweet-scraper` does not support a standalone `since` field. Date filtering must be embedded in the search query string using Twitter's native operator: `$TSLA since:2024-10-20`.
- **Apify free plan**: The free $5/month limit can be exhausted quickly. Apify charges by **Compute Units = RAM × time**; the cost is per actor *call* (startup overhead), not per search term. Fix: both scrapers now batch all news searches into 1 actor call and all thesis searches into 1 actor call → 4 total calls per research run instead of 16. Each full `/equity-research` run costs ~$0.03–0.08 after this fix. The $5 free plan supports ~60–160 research runs/month. Starter plan ($29/month) supports unlimited typical usage.
