# Longtail Brief — the market, told as a daily story

Longtail Brief generates a **daily market-story brief**: one run
produces one dated HTML "issue" that reads like a story a reader
would share — what the numbers *mean*, not a research terminal.

Each issue has five parts:

1. **Masthead + market weather** — one line computed from the total
   market and SOL's 24h move ("The market rose …; SOL did …").
2. **Category rotation** — the top gaining and losing CoinGecko
   categories by 24h market-cap change (categories ≥ $100M market
   cap only), with an inline SVG bar chart and a turnover note where
   the data supports one.
3. **MoneyMap** — a server-rendered SVG treemap of the same
   category universe: each block's size is the category's market
   cap and its colour the category's 24h market-cap change, with
   the remaining categories summed into one aggregate block. It
   maps market-cap share and 24h movement only — computed solely
   from the `/coins/categories` fields, it is not order-flow data,
   and the page says so.
4. **Top movers** — the biggest 24h gainers and losers among liquid
   coins (top 250 by market cap, ≥ $1M 24h volume), each with a
   one-line "what the numbers mean" note **computed** from the data:
   turnover (24h volume / market cap), the move relative to SOL, and
   size context. No news, no catalysts, no invented reasons.
5. **Fresh pools on Solana** — the newest Solana DEX pools, with age
   at fetch time, liquidity and 24h volume exactly as fetched, and
   minutes-old near-zero-liquidity pools flagged plainly as such.

Plus a **data note** in every issue: every source endpoint, its
fetch timestamp, and the keyless limitations. Charts are inline SVG
built server-side in pure Python — no JavaScript, no external
assets, so an issue renders identically anywhere.

Sample output (live run, 2026-12-03): see `samples/`.

Built for the **Long Tail hackathon** (CoinGecko API × Superteam
Earn), **Analytics, Data & Media with CoinGecko Data** track.

## What makes this different

- Daily Solana coverage elsewhere is mostly **news aggregation or
  social posting** — headlines and links gathered from other
  sources. Longtail Brief publishes no news at all.
- Every figure in an issue is **computed from CoinGecko market
  data**: category rotation by 24h market-cap change, top movers
  with notes calculated from the fetched fields (turnover, move
  vs SOL, size tier), and a snapshot of the newest Solana pools.
- The output is a **dated, self-contained HTML issue** built to be
  shared and archived — the same run always produces the same
  page, with a data note listing every source and fetch time.
- It **never invents a narrative**: when the data shows a move but
  no measurable driver, the issue says so instead of attaching a
  story to it.

## Setup

Requirements: Python 3.11+ (standard library only — no dependencies
to install).

```bash
git clone <this repo>
cd longtail-brief
cp .env.example .env        # optional; see below
set -a; source .env; set +a # load the env vars into your shell
```

Configuration (all optional):

| Variable | Meaning |
| --- | --- |
| `COINGECKO_API_KEY` | CoinGecko Pro/Analyst API key. When set, all CoinGecko calls switch to `https://pro-api.coingecko.com` with this key. When unset, Longtail Brief runs keyless (see below). |

Run it:

```bash
python3 run.py                 # today's issue into out/
python3 run.py --out out --no-cache
```

Outputs:

```
out/<YYYY-MM-DD>/index.html   the dated issue
out/<YYYY-MM-DD>/issue.json   the same data, machine-readable
out/index.html                archive index, newest first, rebuilt each run
```

Responses are cached for 300 s in `cache/` and throttled to respect
the shared keyless rate limit; `--no-cache` forces fresh fetches.

## How CoinGecko API is used

CoinGecko is Longtail Brief's only data source. All access goes
through one client module (`longtail_brief/coingecko.py`) — the
API-key switch lives in exactly one place there.

| Endpoint | Used for |
| --- | --- |
| `GET /global` | Masthead market weather: total market-cap 24h change, total market cap & volume, BTC dominance |
| `GET /coins/markets` (top 250 by market cap, 24h change) | Top movers section; SOL's price and 24h change for the weather line and the move-vs-SOL notes |
| `GET /coins/categories` | Category rotation: name, market cap, `market_cap_change_24h`, `volume_24h` (turnover note) |
| `GET /onchain/networks/solana/new_pools` (page 1) | Fresh pools on Solana: pool age, reserve (liquidity), 24h volume, DEX |

**Category route — verified keyless 2026-12-03:** `GET
/coins/categories` answers keyless (HTTP 200) with every field the
rotation section needs, so it is the primary route and **no
fallback is in use**; each issue's data note states this. (The raw
list holds ~780 categories, most of them micro — the issue filters
to ≥ $100M market cap and says so.)

**Keyless mode.** With no API key, all four endpoints above answer,
but the new-pool list is page 1 only (deeper pages return HTTP 401)
and per-address onchain endpoints are not available — Longtail Brief
uses neither, and declares the page-1 limit in every issue. Set
`COINGECKO_API_KEY` and every call goes to the Pro base URL.

Data attribution: every issue page carries "Data from CoinGecko
API", and the data note lists every source URL with its fetch
timestamp.

## How Solana is used

Solana is the brief's home chain and its third section: the fresh-
pool data is **Solana onchain DEX data served by CoinGecko's
onchain endpoints** (`/onchain/networks/solana/new_pools`) — pool
creation time, reserve in USD, 24h volume and DEX for the newest
pools on Solana DEXs. SOL itself anchors the whole brief: the
weather line and every mover note are framed against SOL's 24h
move. Phase 1 makes **no direct Solana RPC reads**; if a small
public-RPC read is added later it will be optional and declared in
the data note.

## What Longtail Brief will not do

- It will not invent a reason for a move: every note is arithmetic
  on fetched fields, templated into a sentence.
- It will not print a category or coin figure it did not fetch:
  missing data is reported as missing.
- It holds no keys, signs nothing, and moves no funds.

## Project layout

```
run.py                  CLI entry point
longtail_brief/
  coingecko.py          CoinGecko client (the one API-key switch)
  gather.py             Fetch + compute the issue (filters, notes)
  charts.py             Inline SVG charts (pure Python strings)
  issue.py              Issue HTML + archive index rendering
  cli.py                Orchestration
samples/                One real sample issue + the archive index
```

## Status

Phase 1 (working core) — built 3 Dec 2026 for the hackathon.
Next: daily hosting/automation (one run per day on a static host),
screenshots, demo video, and an Analyst-key run once the key lands.
