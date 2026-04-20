# Equity Research — Claude Code Skill

A Claude Code skill that researches a stock by scraping **Reddit** and **Twitter/X**, then synthesizes a structured report with:

- 📰 **Top 5 news** (ranked by upvotes / likes+retweets) with fundamental impact analysis
- 🐂 **Bull theses** (3–5 recurring reasons to buy)
- 🐻 **Bear theses** (3–5 recurring concerns)

All data comes from the past 6 months. Sources are limited to Reddit and Twitter/X only.

> ⚠️ This skill surfaces retail investor sentiment. It is **NOT** financial advice.

---

## How It Works

```
/equity-research TSLA

Claude
├── Computes 6-month cutoff date
├── Runs scrape_reddit.py + scrape_twitter.py in parallel (Apify)
│   ├── Reddit: top posts by upvotes from financial subreddits
│   └── Twitter/X: top tweets by likes+retweets
├── Reads both JSON files
└── Synthesizes 3-section report inline
```

Two Apify actor calls per platform (news batch + thesis batch) = **4 total calls per run**, keeping costs low (~$0.03–0.08/run).

---

## Setup

### 1. Prerequisites

- [Claude Code](https://claude.ai/code) installed
- Python 3.11+
- An [Apify](https://apify.com) account (free tier works: ~60–160 runs/month)

### 2. Install dependencies

```bash
pip install -r requirements.txt
```

### 3. Add credentials

Create a `.env` file in your Claude Code workspace root (never commit this):

```bash
APIFY_API_TOKEN=your_apify_token_here
```

Get your Apify token at: **apify.com/account/integrations**

### 4. Install the skill

Copy the `.claude/` folder into your Claude Code workspace root:

```bash
cp -r .claude/ /path/to/your/workspace/
```

Or clone directly into a workspace that already has a `.claude/` folder by merging the `skills/equity-research/` subfolder.

---

## Usage

```
/equity-research TSLA
/equity-research Tesla
/equity-research NVDA
```

Claude accepts either a ticker symbol or company name.

---

## Output Example

```
# Equity Research: Tesla (TSLA)
*Sources: Reddit + Twitter/X | Past 6 months | 2026-04-20*

## 📰 Major News (Top 5 by Readership)

**1. Tesla Plummets 14% In Stock's 11th-Worst Day Ever**
- Date: 2025-06-05
- Source: [Reddit — r/investing](https://reddit.com/...)
- Summary: Shares fell sharply after Elon Musk's political activities...
- Fundamental Impact: Bearish — brand damage reducing demand in key markets

...

## 🐂 Bull Theses

**1. FSD Monetization as a Service**
Full Self-Driving is approaching a commercially viable product...
*Frequency: Very common*

...

## 🐻 Bear Theses

**1. Brand Damage from CEO Controversy**
Musk's political activities have alienated a core buyer demographic...
*Frequency: Very common*

---
⚠️ Disclaimer: Based on Reddit/Twitter user sentiment only. NOT financial advice.
```

---

## Cost

| Plan | Monthly credit | Runs/month (est.) |
|------|---------------|-------------------|
| Free | $5 | ~60–160 |
| Starter ($29) | $29 | unlimited typical use |

Apify charges by **Compute Units (RAM × time)**. Each research run makes 4 actor calls (~$0.03–0.08 total).

---

## Apify Actors Used

| Platform | Actor |
|----------|-------|
| Reddit | `trudax/reddit-scraper-lite` |
| Twitter/X | `apidojo/tweet-scraper` |

---

## File Structure

```
.claude/skills/equity-research/
├── SKILL.md                          # Orchestration instructions for Claude
└── scripts/
    ├── scrape_reddit.py              # Apify Reddit scraper (batched, finance-filtered)
    └── scrape_twitter.py             # Apify Twitter/X scraper (batched, date-filtered)
```

---

## Known Limitations

- Reddit subreddit filter keeps only finance-relevant communities (r/investing, r/stocks, r/wallstreetbets, etc.) to avoid noise from unrelated subreddits
- Twitter/X data quality depends on Apify's `apidojo/tweet-scraper` actor — coverage may vary
- Less-covered tickers (small caps, micro caps) may return sparse data
- Results reflect retail sentiment, not institutional analysis

---

## License

MIT
