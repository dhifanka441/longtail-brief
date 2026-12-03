"""Render one issue (dated HTML) and the archive index page.

Modern app/dashboard design: a clean top bar with the product name,
the computed weather line as a sans headline over a row of stat
cards, and every section as a white card on a soft neutral page —
no newspaper cues. No JavaScript, no external assets, so an issue
renders identically anywhere. Every figure traces to the issue dict
built by gather.py; the data note lists the exact source endpoints
and the fetch timestamps recorded by the client.
"""

import html

from .charts import hbar_chart, moneymap_svg
from .gather import CATEGORY_MIN_MCAP, MOVER_MIN_VOLUME

SANS = ("\"Inter\", \"SF Pro Text\", -apple-system, \"Segoe UI\", "
        "Roboto, \"Noto Sans\", \"Helvetica Neue\", Arial, sans-serif")

CSS = """
  * { box-sizing:border-box; }
  body { background:#f4f4f2; color:#25231e; margin:0;
    padding:28px 16px 64px;
    font-family:__SANS__;
    font-variant-numeric: tabular-nums;
    -webkit-font-smoothing: antialiased; }
  main { max-width: 880px; margin: 0 auto; }
  .appbar { display:flex; align-items:center;
    justify-content:space-between; gap:12px 18px; flex-wrap:wrap;
    margin-bottom:20px; }
  .brand { display:flex; align-items:center; gap:11px;
    font-size:1.07rem; font-weight:800; letter-spacing:-.015em;
    color:#25231e; }
  .brand .mark { width:34px; height:34px; border-radius:10px;
    background:#b3402e; color:#fff; flex:none;
    display:inline-flex; align-items:center; justify-content:center;
    font-size:.78rem; font-weight:800; letter-spacing:.03em; }
  .brand .acc { color:#b3402e; }
  .appmeta { display:flex; align-items:center; gap:8px 14px;
    flex-wrap:wrap; font-size:.83rem; color:#71706a; }
  .appmeta .date { font-weight:650; color:#25231e; }
  .archlink { color:#b3402e; text-decoration:none; font-weight:650;
    background:#fff; border:1px solid #e7e4dc; border-radius:999px;
    padding:6px 14px; }
  .archlink:hover { border-color:#b3402e; }
  .contest-band { margin:0 0 20px; }
  .contest-band span { display:inline-block;
    font-size:.72rem; font-weight:700; letter-spacing:.05em;
    color:#b3402e; background:#faf0ec; border:1px solid #eccdc0;
    border-radius:999px; padding:7px 16px; }
  .weather { font-size:2rem; line-height:1.28; font-weight:800;
    letter-spacing:-.022em; margin:2px 0 22px; }
  .statsband { display:grid;
    grid-template-columns:repeat(auto-fit, minmax(148px, 1fr));
    gap:12px; margin:0 0 26px; }
  .scell { background:#fff; border:1px solid #e7e4dc;
    border-radius:14px; padding:15px 17px 13px;
    box-shadow:0 1px 2px rgba(30,27,20,.04); }
  .scell .lab { display:block;
    font-size:.64rem; font-weight:700; letter-spacing:.12em;
    text-transform:uppercase; color:#71706a; margin-bottom:5px; }
  .scell b { font-size:1.32rem; font-weight:800; letter-spacing:-.015em;
    line-height:1.15; }
  .scell .sub2 { display:block; font-size:.82rem; color:#71706a;
    margin-top:2px; }
  .card { background:#fff; border:1px solid #e7e4dc;
    border-radius:18px; padding:26px 28px 22px; margin:0 0 18px;
    box-shadow:0 1px 2px rgba(30,27,20,.04),
      0 16px 36px -28px rgba(30,27,20,.25); }
  h2 { display:flex; align-items:center; gap:11px;
    font-size:1.18rem; font-weight:750; letter-spacing:-.015em;
    margin:0 0 10px; }
  h2 .no { display:inline-flex; align-items:center; flex:none;
    justify-content:center; width:26px; height:26px;
    background:#b3402e; border-radius:8px; color:#fff;
    font-size:.82rem; font-weight:800; }
  p.lede { line-height:1.62; font-size:.98rem; color:#55534c;
    margin:0 0 6px; }
  .subhead { font-size:.68rem; font-weight:750;
    letter-spacing:.14em; text-transform:uppercase; color:#71706a;
    margin:20px 0 2px; }
  .sheet { margin:0; }
  .row { display:flex; gap:14px; padding:11px 0 10px;
    border-top:1px solid #efede7; }
  .row:first-child { border-top:0; }
  .rk { flex:none; width:1.6em;
    font-size:.88rem; font-weight:700; color:#a3a099; line-height:1.5; }
  .row-main { line-height:1.55; font-size:.97rem; min-width:0; }
  .row-main .note { display:block; margin-top:2px; }
  ol, ul { line-height:1.6; padding-left:1.3em; }
  li { margin:8px 0; }
  .note { color:#71706a; font-size:.9rem; }
  .fig { font-weight:700; }
  .up { color:#2e7d4f; } .down { color:#b3402e; }
  .chart { margin:16px 0 6px; }
  .mm-legend { font-size:.8rem; color:#71706a; margin:4px 0 0; }
  .tablewrap { overflow-x:auto; }
  table { border-collapse:collapse; width:100%; font-size:.93rem; }
  td, th { border-top:1px solid #efede7; padding:11px 10px;
    text-align:left; vertical-align:top; }
  th { border-top:none; color:#71706a; font-weight:700;
    font-size:.68rem; text-transform:uppercase; letter-spacing:.11em;
    padding-top:2px; }
  td.num, th.num { text-align:right; }
  td:first-child, th:first-child { padding-left:0; }
  td:last-child, th:last-child { padding-right:0; }
  .flag { color:#8a5a12; font-size:.86rem; }
  .card.datacard { background:#faf9f6; }
  .datanote { font-size:.88rem; color:#55534c; line-height:1.65; }
  .datanote .eyebrow { font-size:.64rem;
    font-weight:750; letter-spacing:.2em;
    text-transform:uppercase; color:#b3402e; margin-bottom:8px; }
  .datanote p { margin-top:0; }
  .datanote code { font-size:.8rem; word-break:break-all; }
  .arch-headline { font-size:1.7rem; font-weight:800;
    letter-spacing:-.02em; margin:2px 0 18px; }
  .issue-row { display:flex; align-items:center;
    justify-content:space-between; gap:12px;
    padding:15px 18px; border:1px solid #e7e4dc; border-radius:12px;
    background:#fff; color:#25231e; text-decoration:none;
    font-weight:650; margin:0 0 10px; }
  .issue-row:hover { border-color:#b3402e; }
  .issue-row .arr { color:#b3402e; font-weight:800; }
  footer { margin-top:26px; border-top:1px solid #e7e4dc;
    padding-top:16px; text-align:center; color:#71706a;
    font-size:.82rem; line-height:1.6; }
  a { color:#2e7d4f; }
  .muted { color:#71706a; }
  @media (max-width: 560px) {
    body { padding:18px 10px 44px; }
    .weather { font-size:1.55rem; margin-bottom:18px; }
    .card { padding:20px 18px 16px; border-radius:16px; }
    .statsband { grid-template-columns:repeat(2,1fr); }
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


_APPBAR = """<div class="appbar">
    <div class="brand"><span class="mark">LB</span><span>Longtail
      <span class="acc">Brief</span></span></div>
    <div class="appmeta">{meta}</div>
  </div>"""

_BAND = """<div class="contest-band"><span>Built for the Long Tail
    Hackathon — CoinGecko API × Superteam Earn · Analytics, Data
    &amp; Media track</span></div>"""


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
  <section class="card">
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
    market-cap change · hover any block for its figures.</p>
  </section>"""
    mkt = g.get("mcap_change_24h_pct")
    mkt_cell = (f"<div class='scell'><span class='lab'>Market 24h</span>"
                f"<b class='{'up' if (mkt or 0) >= 0 else 'down'}'>"
                f"{_pct(mkt)}</b></div>")
    sol_cell = ""
    if sol:
        sol_cell = (f"<div class='scell'><span class='lab'>SOL</span>"
                    f"<b>{_usd(sol['price'])}</b>"
                    f"<span class='sub2'>{_pct(sol['pct_24h'])} "
                    f"in 24h</span></div>")
    btc_dom = ("n/a" if g['btc_dominance_pct'] is None
               else f"{g['btc_dominance_pct']:.1f}%")
    appbar = _APPBAR.format(meta=(
        f"<span class='date'>{_e(issue['date_long'])}</span>"
        f"<span>Generated {_e(issue['generated_at_utc'])} UTC</span>"
        f"<a class='archlink' href='../index.html'>Issue archive</a>"))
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
  {appbar}
  {_BAND}

  <h1 class="weather">{_e(issue['weather'])}</h1>
  <div class="statsband">{mkt_cell}{sol_cell}
    <div class="scell"><span class="lab">Total market cap</span>
      <b>{_usd(g['total_mcap_usd'])}</b></div>
    <div class="scell"><span class="lab">24h volume</span>
      <b>{_usd(g['total_volume_usd'])}</b></div>
    <div class="scell"><span class="lab">BTC dominance</span>
      <b>{btc_dom}</b></div>
  </div>

  <section class="card">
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
  </section>
{mm_section}
  <section class="card">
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
  </section>

  <section class="card">
  <h2><span class="no">{n_pool}</span>Fresh pools on Solana</h2>
  <p class="lede">The newest Solana DEX pools in CoinGecko's new-pool
    list, exactly as fetched — age, liquidity (reserve) and 24h
    volume. Brand-new pools are flagged as what they are.</p>
  <div class="tablewrap">
  <table>
    <tr><th>Pool</th><th>Age at fetch</th>
      <th class="num">Liquidity (reserve)</th>
      <th class="num">Volume 24h</th></tr>
    {_pool_rows(issue['pools'])}
  </table>
  </div>
  </section>

  <section class="card datacard">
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
  </section>

  <footer>Longtail Brief · Data from CoinGecko API · Not financial
    advice — a story told by the numbers, nothing more.</footer>
</main>
</body>
</html>
"""


def render_index(dates):
    """dates: list of YYYY-MM-DD strings, newest first."""
    items = "".join(
        f"<a class='issue-row' href='{d}/index.html'>"
        f"<span>Longtail Brief — {d}</span>"
        f"<span class='arr'>→</span></a>"
        for d in dates)
    appbar = _APPBAR.format(meta=(
        "<span class='date'>All issues, newest first</span>"))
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
  {appbar}
  {_BAND}
  <h1 class="arch-headline">Issue archive</h1>
  <div>{items}</div>
  <footer>Longtail Brief · Data from CoinGecko API</footer>
</main>
</body>
</html>
"""
