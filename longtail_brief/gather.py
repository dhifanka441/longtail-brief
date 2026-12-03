"""Gather + compute one day's story from CoinGecko responses.

Every number in an issue comes from a fetched field, and every
"what the numbers mean" note is a deterministic template over those
fields (turnover, move vs SOL, size tier, pool age). No news, no
catalysts, no invented reasons — the same discipline as MoveScope.

Stated filters (also printed in each issue):
- Category rotation: categories with market cap >= $100M only
  (the raw list contains hundreds of micro categories whose 24h
  percentages are meaningless noise).
- Top movers: coins in the top 250 by market cap with 24h volume
  >= $1,000,000.
"""

from datetime import datetime, timezone

CATEGORY_MIN_MCAP = 100_000_000
MOVER_MIN_VOLUME = 1_000_000
TOP_N = 5
MONEYMAP_TOP_N = 20


def _f(v):
    try:
        return float(v)
    except (TypeError, ValueError):
        return None


def normalize_pool(raw):
    """Pool normalizer, adapted from MoveScope's analyze.py."""
    a = raw.get("attributes", {})
    rel = raw.get("relationships", {})

    def mint_of(side):
        rid = (rel.get(side, {}).get("data") or {}).get("id", "")
        return rid.split("_", 1)[1] if "_" in rid else rid

    return {
        "address": a.get("address"),
        "name": a.get("name"),
        "dex": (rel.get("dex", {}).get("data") or {}).get("id"),
        "created_at": a.get("pool_created_at"),
        "base_mint": mint_of("base_token"),
        "quote_mint": mint_of("quote_token"),
        "reserve_usd": _f(a.get("reserve_in_usd")),
        "vol_h24": _f((a.get("volume_usd") or {}).get("h24")),
    }


def _turnover(volume, mcap):
    if volume is None or not mcap:
        return None
    return 100.0 * volume / mcap


def _turnover_word(t):
    if t is None:
        return None
    if t < 2:
        return "quiet"
    if t <= 10:
        return "normal"
    return "busy"


def category_note(cat):
    """One-line note ONLY from fetched fields, else None."""
    t = _turnover(cat["volume_24h"], cat["market_cap"])
    if t is None:
        return None
    return (f"Turnover {t:.1f}% of market cap traded in 24h "
            f"({_turnover_word(t)} for a category this size).")


def mover_note(coin, sol_pct):
    """Templated 'what the numbers mean' note, computed only."""
    parts = []
    t = _turnover(coin["total_volume"], coin["market_cap"])
    if t is not None:
        parts.append(f"turnover {t:.1f}% of its market cap in 24h "
                     f"({_turnover_word(t)})")
    if sol_pct is not None and coin["pct_24h"] is not None:
        resid = coin["pct_24h"] - sol_pct
        if abs(resid) < 1.0:
            parts.append("it moved essentially with SOL, so this is "
                         "mostly a market move, not a coin-specific one")
        elif (resid > 0) == (coin["pct_24h"] > 0):
            parts.append(f"it moved {abs(resid):.1f} points beyond SOL's "
                         f"{sol_pct:+.1f}%, so most of the move is its own")
        else:
            parts.append(f"it moved against SOL ({sol_pct:+.1f}%), "
                         f"a coin-specific move of {resid:+.1f} points "
                         f"relative to the market's anchor")
    mcap = coin["market_cap"]
    if mcap is not None:
        tier = ("a large-cap (over $10B), where a move this size "
                "represents a lot of money" if mcap >= 10_000_000_000 else
                "a mid-cap ($1B-$10B)" if mcap >= 1_000_000_000 else
                "a smaller cap (under $1B), where moves this size are "
                "more common")
        parts.append(tier)
    if not parts:
        return None
    return "; ".join(parts) + "."


def gather(client):
    """Fetch everything and compute the issue dict. Pure-ish: the
    only side effect is the client's source log."""
    fetched_at = datetime.now(timezone.utc)
    glob = client.global_market().get("data", {})
    markets = client.markets_top(250)
    cats_raw = client.categories()
    pools_raw = client.new_pools(1)

    global_change = _f(glob.get("market_cap_change_percentage_24h_usd"))
    total_mcap = _f((glob.get("total_market_cap") or {}).get("usd"))
    total_vol = _f((glob.get("total_volume") or {}).get("usd"))
    btc_dom = _f((glob.get("market_cap_percentage") or {}).get("btc"))

    coins = []
    sol = None
    for row in markets:
        c = {
            "id": row.get("id"), "symbol": (row.get("symbol") or "?").upper(),
            "name": row.get("name"),
            "price": _f(row.get("current_price")),
            "market_cap": _f(row.get("market_cap")),
            "total_volume": _f(row.get("total_volume")),
            "pct_24h": _f(row.get("price_change_percentage_24h_in_currency")),
            "rank": row.get("market_cap_rank"),
        }
        coins.append(c)
        if row.get("id") == "solana":
            sol = c
    sol_pct = sol["pct_24h"] if sol else None

    # --- market weather ---------------------------------------------
    if global_change is None:
        weather = "Total market-cap change was not reported today."
    else:
        direction = ("rose" if global_change > 0.05 else
                     "fell" if global_change < -0.05 else "was flat")
        weather = (f"The market {direction} {abs(global_change):.1f}% "
                   f"today")
        if sol_pct is not None:
            rel = ("ahead of the market" if sol_pct - global_change > 0.5
                   else "behind the market" if global_change - sol_pct > 0.5
                   else "in line with the market")
            weather += (f"; SOL did {sol_pct:+.1f}% — {rel}.")
        else:
            weather += "."

    # --- category rotation -------------------------------------------
    cats = []
    for raw in cats_raw:
        change = _f(raw.get("market_cap_change_24h"))
        mcap = _f(raw.get("market_cap"))
        if change is None or mcap is None or mcap < CATEGORY_MIN_MCAP:
            continue
        cat = {"name": raw.get("name"), "market_cap": mcap,
               "change_24h": change, "volume_24h": _f(raw.get("volume_24h"))}
        cat["note"] = category_note(cat)
        cats.append(cat)
    cats_sorted = sorted(cats, key=lambda c: c["change_24h"])
    cat_losers = cats_sorted[:TOP_N]
    cat_gainers = list(reversed(cats_sorted[-TOP_N:]))

    # --- MoneyMap -------------------------------------------------------
    # Where the money sits across the same >= $100M category universe:
    # the MONEYMAP_TOP_N largest categories by market cap, plus one
    # aggregate block for the rest (summed market cap, market-cap-
    # weighted 24h change). Computed ONLY from the fetched
    # /coins/categories fields (market_cap, market_cap_change_24h).
    by_mcap = sorted(cats, key=lambda c: c["market_cap"], reverse=True)
    mm_blocks = [{"name": c["name"], "market_cap": c["market_cap"],
                  "change_24h": c["change_24h"], "aggregate": False}
                 for c in by_mcap[:MONEYMAP_TOP_N]]
    rest = by_mcap[MONEYMAP_TOP_N:]
    if rest:
        rest_mcap = sum(c["market_cap"] for c in rest)
        rest_change = (sum(c["market_cap"] * c["change_24h"]
                           for c in rest) / rest_mcap
                       if rest_mcap else None)
        mm_blocks.append({
            "name": f"All other categories ({len(rest)} more)",
            "market_cap": rest_mcap, "change_24h": rest_change,
            "aggregate": True})
    moneymap = {"blocks": mm_blocks,
                "total_mcap": sum(c["market_cap"] for c in cats),
                "considered": len(cats), "shown": len(mm_blocks)}

    # --- top movers ----------------------------------------------------
    liquid = [c for c in coins
              if c["pct_24h"] is not None
              and (c["total_volume"] or 0) >= MOVER_MIN_VOLUME
              and c["market_cap"] is not None]
    by_pct = sorted(liquid, key=lambda c: c["pct_24h"])
    losers = by_pct[:TOP_N]
    gainers = list(reversed(by_pct[-TOP_N:]))
    for c in gainers + losers:
        c["note"] = mover_note(c, sol_pct)

    # --- fresh pools ---------------------------------------------------
    pools = []
    for raw in pools_raw.get("data", [])[:10]:
        p = normalize_pool(raw)
        age_min = None
        if p["created_at"]:
            created = datetime.fromisoformat(
                p["created_at"].replace("Z", "+00:00"))
            age_min = (fetched_at - created).total_seconds() / 60.0
        p["age_minutes"] = age_min
        flags = []
        if age_min is not None and age_min < 60 and \
                (p["reserve_usd"] or 0) < 10_000:
            flags.append("minutes old with near-zero liquidity — "
                         "treat every figure for it as provisional")
        elif (p["reserve_usd"] or 0) < 1_000:
            flags.append("near-zero liquidity as fetched")
        p["flags"] = flags
        pools.append(p)

    return {
        "date": fetched_at.strftime("%Y-%m-%d"),
        "date_long": fetched_at.strftime("%A, %d %B %Y"),
        "generated_at_utc": fetched_at.strftime("%Y-%m-%dT%H:%M:%SZ"),
        "weather": weather,
        "global": {"mcap_change_24h_pct": global_change,
                   "total_mcap_usd": total_mcap,
                   "total_volume_usd": total_vol,
                   "btc_dominance_pct": btc_dom},
        "sol": sol,
        "categories": {"gainers": cat_gainers, "losers": cat_losers,
                       "considered": len(cats),
                       "min_mcap": CATEGORY_MIN_MCAP},
        "moneymap": moneymap,
        "movers": {"gainers": gainers, "losers": losers,
                   "considered": len(liquid),
                   "universe": len(coins),
                   "min_volume": MOVER_MIN_VOLUME},
        "pools": pools,
        "category_route": ("GET /coins/categories (verified keyless "
                           "2026-12-03, HTTP 200; no fallback in use)"),
        "sources": client.sources,
    }
