"""Render one issue (dated HTML) and the archive index page.

Original newspaper-brief design: warm paper background, serif
headlines, thin rules, restrained colours. No JavaScript, no
external assets. Every figure traces to the issue dict built by
gather.py; the data note lists the exact source endpoints and the
fetch timestamps recorded by the client.
"""

import html

from .charts import hbar_chart, moneymap_svg
from .gather import CATEGORY_MIN_MCAP, MOVER_MIN_VOLUME

SANS = ("\"Inter\", \"SF Pro Text\", -apple-system, \"Segoe UI\", "
        "Roboto, \"Noto Sans\", \"Helvetica Neue\", Arial, sans-serif")

CSS = """
  body { background:#eae5d8; color:#2b2620; margin:0;
    padding:36px 16px 72px;
    font-family: Georgia, 'Times New Roman', serif;
    -webkit-font-smoothing: antialiased; }
  main { max-width: 820px; margin: 0 auto; background:#fdfcf8;
    border:1px solid #d5cdb8; border-radius:3px;
    padding:44px 52px 36px;
    box-shadow:0 1px 2px rgba(43,38,32,.06),
      0 24px 56px -16px rgba(43,38,32,.22); }
  .kicker { text-align:center; letter-spacing:.34em; font-size:.66rem;
    text-transform:uppercase; color:#8a8172; margin-bottom:4px;
    font-family:__SANS__; font-weight:600; }
  h1 { text-align:center; font-size:3.35rem; line-height:1.02;
    letter-spacing:-.022em; margin:4px 0 6px; font-weight:700; }
  .dateline { text-align:center; color:#7a7264; font-size:.84rem;
    font-family:__SANS__; letter-spacing:.02em;
    border-bottom:3px solid #2b2620; padding-bottom:15px; }
  .rule-accent { height:1px; background:#b3402e; margin-top:3px; }
  .contest-band { text-align:center; margin:20px 0 0; }
  .contest-band span { display:inline-block; font-family:__SANS__;
    font-size:.72rem; font-weight:700; letter-spacing:.05em;
    color:#b3402e; background:#f8ede8; border:1px solid #e2c2b4;
    border-radius:999px; padding:7px 16px; }
  .mm-legend { font-family:__SANS__; font-size:.78rem; color:#7a7264;
    margin:2px 0 0; }
  .weather { font-size:1.58rem; line-height:1.42; text-align:left;
    margin:30px 2px 20px; padding-left:22px; font-style:italic;
    border-left:3px solid #b3402e; }
  .statsband { display:grid; grid-template-columns:repeat(4,1fr);
    border-top:1px solid #e0dac8; border-bottom:1px solid #e0dac8;
    margin:0 0 6px; }
  .scell { padding:13px 16px 12px 0; }
  .scell + .scell { border-left:1px solid #e0dac8;
    padding-left:16px; }
  .scell .lab { display:block; font-family:__SANS__;
    font-size:.66rem; font-weight:700; letter-spacing:.13em;
    text-transform:uppercase; color:#8a8172; margin-bottom:4px; }
  .scell b { font-size:1.28rem; font-weight:700; letter-spacing:-.01em;
    font-variant-numeric:tabular-nums; line-height:1.15; }
  .scell .sub2 { display:block; font-size:.84rem; color:#7a7264;
    font-variant-numeric:tabular-nums; margin-top:1px; }
  h2 { font-size:1.42rem; font-weight:700; letter-spacing:-.012em;
    border-bottom:1px solid #ddd6c6; padding-bottom:10px;
    margin:42px 0 14px; }
  h2 .no { display:inline-flex; align-items:center;
    justify-content:center; width:1.55em; height:1.55em;
    background:#b3402e; border-radius:50%; color:#fdfcf8;
    margin-right:.5em; font-size:.8em; vertical-align:.1em;
    font-family:__SANS__; font-weight:800;
    font-variant-numeric:tabular-nums; }
  p.lede { line-height:1.62; font-size:1.02rem; margin:0 0 6px; }
  .subhead { font-family:__SANS__; font-size:.7rem; font-weight:750;
    letter-spacing:.15em; text-transform:uppercase; color:#2b2620;
    margin:20px 0 2px; }
  .sheet { margin:0; }
  .row { display:flex; gap:16px; padding:11px 0 10px;
    border-top:1px solid #e7e1cf; }
  .row:first-child { border-top:0; }
  .rk { flex:none; width:1.7em; font-family:__SANS__;
    font-size:.95rem; font-weight:800; color:#a2987f;
    font-variant-numeric:tabular-nums; line-height:1.45; }
  .row-main { line-height:1.55; font-size:1rem; min-width:0; }
  .row-main .note { display:block; margin-top:2px; }
  ol, ul { line-height:1.6; padding-left:1.3em; }
  li { margin:8px 0; }
  .note { color:#5c5546; font-size:.92rem; }
  .fig { font-variant-numeric: tabular-nums; font-weight:700; }
  .up { color:#2e7d4f; } .down { color:#b3402e; }
  .chart { margin:18px 0 8px; }
  table { border-collapse:collapse; width:100%; font-size:.95rem; }
  td, th { border-top:1px solid #ddd6c6; padding:11px 8px;
    text-align:left; vertical-align:top; }
  th { border-top:none; color:#7a7264; font-weight:600;
    font-family:__SANS__;
    font-size:.7rem; text-transform:uppercase; letter-spacing:.11em; }
  td.num, th.num { text-align:right; font-variant-numeric:tabular-nums; }
  td:first-child, th:first-child { padding-left:0; }
  td:last-child, th:last-child { padding-right:0; }
  .flag { color:#8a5a12; font-size:.88rem; }
  .datanote { font-size:.88rem; color:#5c5546; line-height:1.65;
    background:#fdfcf8; border:1px solid #ddd6c6; border-radius:4px;
    padding:20px 22px 14px; }
  .datanote .eyebrow { font-family:__SANS__; font-size:.66rem;
    font-weight:750; letter-spacing:.22em;
    text-transform:uppercase; color:#b3402e; margin-bottom:8px; }
  .datanote p { margin-top:0; }
  .datanote code { font-size:.8rem; word-break:break-all; }
  footer { margin-top:38px; border-top:1px solid #ddd6c6;
    padding-top:15px; text-align:center; color:#7a7264;
    font-family:__SANS__;
    font-size:.82rem; line-height:1.6; }
  a { color:#2e7d4f; }
  .muted { color:#7a7264; }
  @media (max-width: 560px) {
    body { padding:16px 8px 44px; }
    main { padding:30px 22px 26px; }
    h1 { font-size:2.2rem; }
    .weather { font-size:1.3rem; padding-left:15px; margin-top:24px; }
    .statsband { grid-template-columns:repeat(2,1fr); }
    .scell:nth-child(odd) { border-left:0; padding-left:0; }
    h2 { margin-top:36px; }
  }
""".replace("__SANS__", SANS)


def _e(v):
    return html.escape(str(v))


def _pct(x):
    return "n/a" if x is None else f"{x:+.1f}%"


def _usd(x):
    if x is None:
        return "n/a"
    if x >= 1_000_000_000:
        return f"${x/1_000_000_000:,.2f}B"
    if x >= 1_000_000:
        return f"${x/1_000_000:,.1f}M"
    if x >= 1_000:
        return f"${x:,.0f}"
    return f"${x:,.2f}"


def _price(x):
    if x is None:
        return "n/a"
    if x >= 1:
        return f"${x:,.2f}"
    if x >= 0.01:
        return f"${x:.4f}"
    return "$" + f"{x:.8f}".rstrip("0")


def _age(minutes):
    if minutes is None:
        return "age unknown"
    if minutes < 60:
        return f"{minutes:.0f} min old"
    if minutes < 60 * 24:
        return f"{minutes/60:.1f} h old"
    return f"{minutes/(60*24):.1f} d old"


def _cat_rows(cats):
    return "".join(
        f"<div class='row'><span class='rk'>{i}</span>"
        f"<div class='row-main'><b>{_e(c['name'])}</b> — "
        f"<span class='fig {'up' if c['change_24h'] >= 0 else 'down'}'>"
        f"{_pct(c['change_24h'])}</span> in 24h market cap "
        f"({_usd(c['market_cap'])})"
        + (f"<span class='note'>{_e(c['note'])}</span>"
           if c.get("note") else "")
        + "</div></div>"
        for i, c in enumerate(cats, 1))


def _mover_rows(coins):
    return "".join(
        f"<div class='row'><span class='rk'>{i}</span>"
        f"<div class='row-main'><b>{_e(c['name'])} "
        f"({_e(c['symbol'])})</b> — "
        f"<span class='fig {'up' if c['pct_24h'] >= 0 else 'down'}'>"
        f"{_pct(c['pct_24h'])}</span> to {_price(c['price'])} "
        f"(market cap {_usd(c['market_cap'])}, 24h volume "
        f"{_usd(c['total_volume'])})"
        + (f"<span class='note'>What the numbers mean: "
           f"{_e(c['note'])}</span>" if c.get("note") else "")
        + "</div></div>"
        for i, c in enumerate(coins, 1))


def _pool_rows(pools):
    rows = ""
    for p in pools:
        flags = "".join(f"<br><span class='flag'>⚑ {_e(f)}</span>"
                        for f in p["flags"])
        rows += (f"<tr><td>{_e(p['name'] or '?')}<br>"
                 f"<span class='muted'>{_e(p['dex'] or '')}</span></td>"
                 f"<td>{_age(p['age_minutes'])}</td>"
                 f"<td class='num'>{_usd(p['reserve_usd'])}</td>"
                 f"<td class='num'>{_usd(p['vol_h24'])}{flags}</td></tr>")
    return rows


def render_issue(issue):
    g, sol = issue["global"], issue["sol"]
    cats, mov = issue["categories"], issue["movers"]
    cat_chart = hbar_chart(
        [(c["name"], c["change_24h"]) for c in cats["gainers"]]
        + [(c["name"], c["change_24h"]) for c in cats["losers"]])
    mov_items = sorted(
        [(f"{c['symbol']}", c["pct_24h"]) for c in mov["gainers"]]
        + [(f"{c['symbol']}", c["pct_24h"]) for c in mov["losers"]],
        key=lambda t: t[1], reverse=True)
    mov_chart = hbar_chart(mov_items)
    sources = "".join(
        f"<li><code>{_e(s['url'])}</code> — fetched "
        f"{_e(s['fetched_at_utc'])} UTC"
        f"{' (served from local cache)' if s.get('from_cache') else ''}"
        f"</li>" for s in issue["sources"])
    mm = issue.get("moneymap") or {}
    mm_section = ""
    n_mov, n_pool, n_note = 2, 3, 4
    if mm.get("blocks"):
        n_mov, n_pool, n_note = 3, 4, 5
        mm_svg = moneymap_svg(
            [dict(b, value_text=_usd(b["market_cap"]))
             for b in mm["blocks"]])
        mm_section = f"""
  <h2><span class="no">2</span>MoneyMap</h2>
  <p class="lede">MoneyMap — where the money sits, and which way it
    moved in the last 24 hours. Each block is one CoinGecko category:
    its size is the category's market cap, its colour the category's
    24h market-cap change (green up, red down, deeper colour for a
    bigger move, the scale capping at a 10% move). The map shows the
    largest categories of the {mm['considered']} with at least
    {_usd(CATEGORY_MIN_MCAP)} in market cap; the last block sums all
    the others (its change is their market-cap-weighted average).
    Categories overlap — one coin can belong to several — so read
    the map as a comparison of category sizes, not slices of one
    pie. It maps market-cap share and 24h movement only; it is not
    order-flow data.</p>
  <div class="chart">{mm_svg}</div>
  <p class="mm-legend">Block size = market cap · colour = 24h
    market-cap change · hover any block for its figures.</p>"""
    sol_cell = ""
    if sol:
        sol_cell = (f"<div class='scell'><span class='lab'>SOL</span>"
                    f"<b>{_usd(sol['price'])}</b>"
                    f"<span class='sub2'>{_pct(sol['pct_24h'])} "
                    f"in 24h</span></div>")
    btc_dom = ("n/a" if g['btc_dominance_pct'] is None
               else f"{g['btc_dominance_pct']:.1f}%")
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Longtail Brief — {_e(issue['date_long'])}</title>
<style>{CSS}</style>
</head>
<body>
<main>
  <div class="kicker">A daily market-story brief</div>
  <h1>Longtail Brief</h1>
  <div class="dateline">{_e(issue['date_long'])} · generated
    {_e(issue['generated_at_utc'])} UTC</div>
  <div class="rule-accent"></div>
  <div class="contest-band"><span>Built for the Long Tail
    Hackathon — CoinGecko API × Superteam Earn · Analytics, Data
    &amp; Media track</span></div>

  <p class="weather">{_e(issue['weather'])}</p>
  <div class="statsband">{sol_cell}
    <div class="scell"><span class="lab">Total market cap</span>
      <b>{_usd(g['total_mcap_usd'])}</b></div>
    <div class="scell"><span class="lab">24h volume</span>
      <b>{_usd(g['total_volume_usd'])}</b></div>
    <div class="scell"><span class="lab">BTC dominance</span>
      <b>{btc_dom}</b></div>
  </div>

  <h2><span class="no">1</span>Category rotation</h2>
  <p class="lede">Where market cap moved today, by CoinGecko category
    ({cats['considered']} categories with at least
    {_usd(CATEGORY_MIN_MCAP)} in market cap; smaller categories are
    excluded because their percentages are mostly noise).</p>
  <div class="chart">{cat_chart}</div>
  <p class="subhead">Gaining</p>
  <div class="sheet">{_cat_rows(cats['gainers'])}</div>
  <p class="subhead">Losing</p>
  <div class="sheet">{_cat_rows(cats['losers'])}</div>
{mm_section}
  <h2><span class="no">{n_mov}</span>Top movers</h2>
  <p class="lede">The biggest 24h moves among liquid coins — the top
    {mov['universe']} by market cap, filtered to at least
    {_usd(MOVER_MIN_VOLUME)} in 24h volume ({mov['considered']} coins
    qualified). Notes are computed from the figures themselves;
    Longtail Brief does not report causes it cannot see in the data.</p>
  <div class="chart">{mov_chart}</div>
  <p class="subhead">Gainers</p>
  <div class="sheet">{_mover_rows(mov['gainers'])}</div>
  <p class="subhead">Losers</p>
  <div class="sheet">{_mover_rows(mov['losers'])}</div>

  <h2><span class="no">{n_pool}</span>Fresh pools on Solana</h2>
  <p class="lede">The newest Solana DEX pools in CoinGecko's new-pool
    list, exactly as fetched — age, liquidity (reserve) and 24h
    volume. Brand-new pools are flagged as what they are.</p>
  <table>
    <tr><th>Pool</th><th>Age at fetch</th>
      <th class="num">Liquidity (reserve)</th>
      <th class="num">Volume 24h</th></tr>
    {_pool_rows(issue['pools'])}
  </table>

  <h2><span class="no">{n_note}</span>Data note</h2>
  <div class="datanote">
    <div class="eyebrow">Data note</div>
    <p>Category data route: {_e(issue['category_route'])}.
    Keyless limitations: the new-pool list is page 1 only without an
    API key, and per-address onchain endpoints are not used. All
    figures come from the endpoints below; nothing is estimated or
    filled in. Notes are arithmetic on the fetched fields (turnover =
    24h volume / market cap; move vs SOL = coin 24h change minus
    SOL's 24h change). MoneyMap is computed from the same
    GET /coins/categories response listed below — block size is the
    category's market cap and colour its market_cap_change_24h; it
    maps market-cap share and 24h movement only, not order flow.</p>
    <ul>{sources}</ul>
  </div>

  <footer>Longtail Brief · Data from CoinGecko API · Not financial
    advice — a story told by the numbers, nothing more.</footer>
</main>
</body>
</html>
"""


def render_index(dates):
    """dates: list of YYYY-MM-DD strings, newest first."""
    items = "".join(
        f"<li><a href='{d}/index.html'>Longtail Brief — {d}</a></li>"
        for d in dates)
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Longtail Brief — archive</title>
<style>{CSS}</style>
</head>
<body>
<main>
  <div class="kicker">A daily market-story brief</div>
  <h1>Longtail Brief</h1>
  <div class="dateline">All issues, newest first</div>
  <div class="rule-accent"></div>
  <div class="contest-band"><span>Built for the Long Tail
    Hackathon — CoinGecko API × Superteam Earn · Analytics, Data
    &amp; Media track</span></div>
  <ol>{items}</ol>
  <footer>Longtail Brief · Data from CoinGecko API</footer>
</main>
</body>
</html>
"""
