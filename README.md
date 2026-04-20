# Narrative Thesis — Claude Code Skill

A Claude Code skill that builds a **narrative thesis** on any stock by reading what real investors are actually saying on Reddit and Twitter/X over the past 6 months — not analyst reports, not price targets, but the ground-level story: what happened, who's buying and why, who's skeptical and why.

Type one command. Get back a structured briefing:

- 📰 **Top 5 news events** ranked by how much the internet talked about them, each with a plain-English assessment of what it means for the company
- 🐂 **Bull thesis** — the 3–5 strongest recurring arguments for owning the stock
- 🐻 **Bear thesis** — the 3–5 strongest recurring concerns

> ⚠️ This skill surfaces retail investor sentiment from public social media. It is **NOT** financial advice.

---

## Architecture

```mermaid
flowchart TD
    User(["👤 You\n/narrative-thesis TSLA"])
    User --> Claude

    subgraph Claude ["🤖 Claude Code — The Orchestrator"]
        direction TB
        Skill["📋 SKILL.md\nThe recipe: what to do\nand in what order"]
        Skill --> Scripts["Runs 2 scripts in parallel"]
    end

    subgraph Scrapers ["⚡ Apify — Data Collection Service"]
        direction LR
        Reddit["Reddit Scraper\ntrudax/reddit-scraper-lite\n\nFinds top posts by upvotes\nfrom r/investing, r/stocks,\nr/wallstreetbets, etc."]
        Twitter["Twitter/X Scraper\napidojo/tweet-scraper\n\nFinds top tweets\nby likes + retweets"]
    end

    Scripts --> |"scrape_reddit.py\n2 batched API calls"| Reddit
    Scripts --> |"scrape_twitter.py\n2 batched API calls"| Twitter

    Reddit --> |"JSON: news posts\n+ thesis posts"| Data
    Twitter --> |"JSON: news tweets\n+ thesis tweets"| Data

    subgraph Data ["💾 Local Temp Files (.tmp/)"]
        RJ["equity_TSLA_reddit.json\nPosts tagged: news or thesis\nSorted by upvote score"]
        TJ["equity_TSLA_twitter.json\nTweets tagged: news or thesis\nSorted by engagement"]
    end

    Data --> Synthesis

    subgraph Synthesis ["🧠 Claude — Synthesis"]
        Read["Reads both JSON files"]
        Read --> Analyze["Clusters recurring themes\nacross Reddit + Twitter"]
        Analyze --> Report["Writes the Narrative Thesis"]
    end

    Report --> Output(["📄 Your Report\n─────────────\n📰 Top 5 News\n🐂 Bull Thesis\n🐻 Bear Thesis"])
```

**In plain English:** You type a ticker. Claude reads a recipe (SKILL.md) that tells it to run two scripts in parallel — one collects Reddit posts, one collects tweets — both via Apify, a web scraping service. The scripts return structured data (news vs. thesis, ranked by engagement). Claude then reads that data and writes your report. The whole thing takes about 2–3 minutes.

---

## Setup

### 1. Prerequisites

- [Claude Code](https://claude.ai/code) installed
- Python 3.11+
- An [Apify](https://apify.com) account (free tier: ~60–160 runs/month)

### 2. Install dependencies

```bash
pip install -r requirements.txt
```

### 3. Add your Apify token

Create a `.env` file in your Claude Code workspace root — never commit this file:

```bash
APIFY_API_TOKEN=your_apify_token_here
```

Get your token at **apify.com/account/integrations**

### 4. Install the skill

Copy the `.claude/` folder into your Claude Code workspace root:

```bash
cp -r .claude/ /path/to/your/workspace/
```

---

## Usage

```
/narrative-thesis TSLA
/narrative-thesis Tesla
/narrative-thesis NVDA
```

Claude accepts either a ticker symbol or a company name.

---

## Output Example

```
# Narrative Thesis: Tesla (TSLA)
*Sources: Reddit + Twitter/X | Past 6 months | 2026-04-20*

## 📰 Major News (Top 5 by Readership)

**1. Tesla Plummets 14% In Stock's 11th-Worst Day Ever**
- Date: 2025-06-05
- Source: Reddit — r/investing
- Summary: Shares fell sharply following backlash over Elon Musk's
  political activities, with multiple reports of cancelled orders in Europe.
- Fundamental Impact: Bearish — brand damage reducing demand in key markets

## 🐂 Bull Thesis

**1. Full Self-Driving as a Recurring Revenue Stream**
FSD is approaching a commercially deployable product. If Tesla transitions
from one-time purchases to a subscription model, it unlocks a high-margin
recurring revenue layer that the market hasn't fully priced in.
*Frequency: Very common*

## 🐻 Bear Thesis

**1. Brand Damage from CEO Controversy**
Musk's political activities have alienated a core buyer demographic —
environmentally-minded early adopters — with measurable impact on
European and coastal US sales volumes.
*Frequency: Very common*

---
⚠️ Based on Reddit/Twitter user sentiment only. NOT financial advice.
```

---

## Cost

Apify charges by **Compute Units (RAM × time)** — you pay per actor run, not per search term. This skill batches all searches into 4 total actor calls per research run to keep costs minimal.

| Plan | Monthly credit | Estimated runs/month |
|------|---------------|----------------------|
| Free | $5 | ~60–160 |
| Starter ($29/mo) | $29 | unlimited typical use |

---

## Apify Actors Used

| Platform | Actor | What it does |
|----------|-------|-------------|
| Reddit | `trudax/reddit-scraper-lite` | Searches Reddit sorted by top (upvotes), filtered to financial subreddits |
| Twitter/X | `apidojo/tweet-scraper` | Searches Twitter/X sorted by Top (likes + retweets) |

---

## File Structure

```
.claude/skills/narrative-thesis/
├── SKILL.md                     # The recipe Claude follows
└── scripts/
    ├── scrape_reddit.py         # Reddit scraper — batched, finance-filtered
    └── scrape_twitter.py        # Twitter/X scraper — batched, date-filtered
```

---

## Known Limitations

- Reddit results are filtered to financial subreddits only (r/investing, r/stocks, r/wallstreetbets, etc.) to prevent noise from unrelated communities
- Twitter/X coverage varies by ticker; high-volume stocks (TSLA, NVDA, AAPL) return rich data; micro-caps may not
- Results reflect retail/social media sentiment — not institutional views
- 6-month window uses Apify's `time: year` filter; posts are post-processed to drop items before the cutoff

---

## License

MIT
