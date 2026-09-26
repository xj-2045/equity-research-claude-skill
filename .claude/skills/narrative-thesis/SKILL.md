---
name: narrative-thesis
description: Build a narrative thesis on a stock by scraping Reddit and Twitter/X for the past 6 months, then synthesize a 3-section report: top news by readership, bull theses, and bear theses. Trigger when user asks for a narrative thesis, equity research, stock analysis, bull/bear case, or sentiment on a ticker or company name.
allowed-tools: Bash, Read, Write
---

# Equity Research Skill

## Goal
Given a stock ticker or company name, scrape Reddit (sorted by upvotes) and Twitter/X (sorted by likes+retweets) for the past 6 months, synthesize a structured report, and produce a formatted **1-pager .docx** with Major News, Bull Theses, and Bear Theses — each thesis linked back to its source posts.

**Disclaimer**: This report is based on Reddit and Twitter/X user sentiment only. It is NOT financial advice. Always do your own research.

## Prerequisites
`.env` at the workspace root (the folder containing `.claude/`) must contain:
```
APIFY_API_TOKEN=...
```

## Input Parsing

0. **Prompt for company name**: Ask the user directly: "What company would you like to analyze?" (ticker or company name). Wait for their response.

1. Accept either a ticker (`TSLA`) or company name (`Tesla`). Resolve to **both** ticker and full company name before proceeding.
   - If only a name is given, infer the standard ticker (e.g. "Tesla" → "TSLA", "Apple" → "AAPL").
   - If ambiguous, ask the user to clarify by responding with the full company name or ticker.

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
# run from the workspace root
source .env 2>/dev/null || true && \
python3 .claude/skills/narrative-thesis/scripts/scrape_reddit.py \
  --ticker {TICKER} \
  --company "{COMPANY}" \
  --cutoff {CUTOFF_DATE} \
  --output .tmp/equity_{TICKER}_reddit.json \
  > .tmp/equity_{TICKER}_reddit.log 2>&1 &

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

## Step 3 — Synthesize and write the synthesis JSON

Synthesize the scraped data into a structured JSON file at `.tmp/equity_{TICKER}_synthesis.json`.

**Schema:**
```json
{
  "ticker": "{TICKER}",
  "company": "{COMPANY}",
  "date": "{TODAY_DATE}",
  "news": [
    {
      "headline": "Short headline (≤8 words)",
      "detail": "Date — 1–2 sentence summary with fundamental impact (Bullish/Bearish/Neutral and why).",
      "refs": [
        {"label": "@author or r/subreddit", "url": "https://..."},
        {"label": "@author2", "url": "https://..."}
      ]
    }
  ],
  "bulls": [
    {
      "headline": "Thesis title (≤6 words)",
      "detail": "2–3 sentence explanation with specifics — numbers, dates, product names where found.",
      "refs": [
        {"label": "@author", "url": "https://..."}
      ]
    }
  ],
  "bears": [
    {
      "headline": "Thesis title (≤6 words)",
      "detail": "2–3 sentence explanation with specifics.",
      "refs": [
        {"label": "@author", "url": "https://..."}
      ]
    }
  ]
}
```

**Rules:**
- `news`: top 5 items ranked by `score` or `engagement`. Each `refs` entry must be a real URL from the scraped data that directly supports the headline.
- `bulls` / `bears`: 4 theses each, clustered from `query_type: "thesis"` items. Each `refs` list should include 1–3 source URLs from actual posts that articulate that thesis. Pick the highest-engagement posts as refs.
- All `label` values should be the Twitter `@author` handle or Reddit `r/subreddit` name from the scraped item.
- Keep `headline` short enough to fit on one bold line in the doc.

Write the JSON to `.tmp/equity_{TICKER}_synthesis.json`.

## Step 4 — Generate the 1-pager .docx

Run the formatter script — it reads the synthesis JSON and produces the formatted Word document:

```bash
# run from the workspace root
python3 .claude/skills/narrative-thesis/scripts/generate_1pager.py \
  --input .tmp/equity_{TICKER}_synthesis.json
```

Output: `.tmp/equity_{TICKER}_1pager.docx`

Open the file so the user can review it:
```bash
open ".tmp/equity_{TICKER}_1pager.docx"
```

## Step 5 — Print the markdown report (inline)

Also display the full report inline in chat using this structure, for quick reading without opening the doc:

---

# Equity Research: {COMPANY} ({TICKER})
*Sources: Reddit + Twitter/X | Past 6 months | {TODAY_DATE}*

## 📰 Major News (Top 5 by Readership)

**{N}. {Headline}**
- **Date**: {date}
- **Source**: [{platform} — {author or subreddit}]({url})
- **Summary**: {detail from synthesis}
- **Fundamental Impact**: {Bullish / Bearish / Neutral} — {reason}

## 🐂 Bull Theses

**{N}. {Thesis Title}**
{detail}
*Sources: {comma-separated ref labels with links}*

## 🐻 Bear Theses

**{N}. {Thesis Title}**
{detail}
*Sources: {comma-separated ref labels with links}*

---

*⚠️ Disclaimer: Based entirely on Reddit and Twitter/X user-generated content. NOT financial advice. Always do your own due diligence.*

---

## Error Handling

- **Empty JSON file**: The scraper may return 0 results if the Apify actor finds nothing. Read the `.log` file to check. Try running with a more common ticker first (e.g. TSLA, AAPL) to verify the setup works.
- **Missing `query_type` field**: Treat items without this field as `"news"` type.
- **Sparse data** (< 5 items total): Note in the report that data is limited and results may not be representative.
- **Actor not found**: Check the Apify actor slug in the script — slugs can change. Verify at apify.com/store.
- **generate_1pager.py fails**: Check that `python-docx` is installed (`pip install python-docx`). Read the error message — most issues are malformed JSON in the synthesis file.

## Learnings
- **Reddit subreddit filter required**: Without filtering by `FINANCIAL_SUBREDDITS`, searches like "TSLA bull case" return off-topic posts (r/AITA, r/pics, etc.). The `is_financial_subreddit()` filter in `scrape_reddit.py` fixes this.
- **Twitter `since` parameter**: `apidojo/tweet-scraper` does not support a standalone `since` field. Date filtering must be embedded in the search query string using Twitter's native operator: `$TSLA since:2024-10-20`.
- **Apify free plan**: The free $5/month limit can be exhausted quickly. Apify charges by **Compute Units = RAM × time**; the cost is per actor *call* (startup overhead), not per search term. Fix: both scrapers now batch all news searches into 1 actor call and all thesis searches into 1 actor call → 4 total calls per research run instead of 16. Each full run costs ~$0.03–0.08. The $5 free plan supports ~60–160 research runs/month. Starter plan ($29/month) supports unlimited typical usage.
- **1-pager format**: The output doc uses a 3-row × 2-col table layout: full-width Major News header + content rows, then side-by-side Bulls | Bears. Bold headlines, 8–8.5pt body text, clickable hyperlinks for source refs. Script: `scripts/generate_1pager.py`. Synthesis JSON intermediary: `.tmp/equity_{TICKER}_synthesis.json`.
