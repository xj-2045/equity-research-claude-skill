# Narrative Thesis — Claude Code Skill

A Claude Code skill that builds a **narrative thesis** on any stock by reading what real investors are actually saying on Reddit and Twitter/X over the past 6 months — not analyst reports, not price targets, but the ground-level story: what happened, who's buying and why, who's skeptical and why.

Type one command. Get back two things:

1. **A formatted 1-pager `.docx`** — a bordered table with Major News at the top, and Bulls | Bears side-by-side below. Every thesis links back to its original post. Opens automatically in Word/Pages.
2. **A full markdown report** printed inline in chat for quick reading.

Contents:
- 📰 **Top 5 news events** ranked by readership, each with a plain-English fundamental impact assessment
- 🐂 **Bull thesis** — the 4 strongest recurring arguments for owning the stock, with source links
- 🐻 **Bear thesis** — the 4 strongest recurring concerns, with source links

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
        Analyze --> JSON["Writes synthesis JSON\n(news + bulls + bears\nwith source URLs)"]
    end

    JSON --> |"equity_TSLA_synthesis.json"| Formatter

    subgraph Formatter ["📄 generate_1pager.py"]
        Docx["Builds formatted .docx\nTable layout + bold headlines\n+ clickable source links"]
    end

    Formatter --> Output(["✅ Two Outputs\n──────────────────────\n📄 equity_TSLA_1pager.docx\n   (opens automatically)\n💬 Markdown report in chat"])
```

**In plain English:** You type a ticker. Claude scrapes Reddit and Twitter in parallel via Apify, synthesizes the data into a structured JSON, then runs `generate_1pager.py` to produce a formatted Word doc — Major News on top, Bulls and Bears side-by-side below, each thesis linking back to its original post. The whole thing takes about 2–3 minutes.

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

## Output

### 1. 1-Pager `.docx` (opens automatically)

```
┌──────────────────────────────────────────────────────┐
│ Tesla (TSLA) — Equity Research                       │
│ Sources: Reddit + Twitter/X  |  April 20, 2026       │
├──────────────────────────────────────────────────────┤
│ 📰  Major News                                       │
│  • Tesla Plummets 14% — Shares fell sharply...       │
│    ↳ @user1  ·  r/investing                          │
│  • FSD V13 Launch — Full autonomous capability...    │
│    ↳ @user2  ·  @user3                               │
│  • ... (5 items total)                               │
├───────────────────────────┬──────────────────────────┤
│ 🐂  Bulls                 │ 🐻  Bears                │
│ • FSD Revenue Stream      │ • Brand Damage from CEO  │
│   If Tesla transitions... │   Musk's activities...   │
│   ↳ @bull1  ·  @bull2     │   ↳ @bear1               │
│ • ... (4 items total)     │ • ... (4 items total)    │
└───────────────────────────┴──────────────────────────┘
⚠️ Disclaimer: Retail sentiment only. NOT financial advice.
```

Every `↳` line contains **clickable hyperlinks** to the original Reddit posts or tweets.

### 2. Markdown report (printed in chat)

A full structured report also prints inline — same content, readable without opening the file.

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
    ├── scrape_twitter.py        # Twitter/X scraper — batched, date-filtered
    └── generate_1pager.py       # Formats synthesis JSON → .docx 1-pager
```

**Intermediate files** (written to `.tmp/`, not committed):

| File | Description |
|------|-------------|
| `equity_{TICKER}_reddit.json` | Raw Reddit posts (news + thesis) |
| `equity_{TICKER}_twitter.json` | Raw tweets (news + thesis) |
| `equity_{TICKER}_synthesis.json` | Claude's structured synthesis with source URLs |
| `equity_{TICKER}_1pager.docx` | **Final output** — the formatted 1-pager |

---

## Known Limitations

- Reddit results are filtered to financial subreddits only (r/investing, r/stocks, r/wallstreetbets, etc.) to prevent noise from unrelated communities
- Twitter/X coverage varies by ticker; high-volume stocks (TSLA, NVDA, AAPL) return rich data; micro-caps may not
- Results reflect retail/social media sentiment — not institutional views
- 6-month window uses Apify's `time: year` filter; posts are post-processed to drop items before the cutoff

---

## License

MIT
