"""Inline SVG charts, built as pure Python strings — no JavaScript,
no external assets, so an issue renders identically from disk, in an
email, or on any static host.

One chart type: a diverging horizontal bar chart for signed
percentages (category rotation, top movers). Every row sits on a
full-width track so the eye reads position, not just length; labels
live in their own column, values are set in ink (never muted) at the
bar's end, and a single zero rule anchors the scale. Colours are the
brief's modern dashboard tones — a deep green and a muted brick red
on soft neutral greys, set in the same sans stack as the pages.
"""

import html

W = 720
LABEL_W = 178
VALUE_W = 62
BAR_H = 20
GAP = 7
TOP_PAD = 4

POS = "#2f7a52"
NEG = "#b0523f"
AXIS = "#a3a099"
GRID = "#e8e6e1"
TRACK = "#f2f1ed"
TEXT = "#25231e"
FONT = ('"Inter", "SF Pro Text", -apple-system, "Segoe UI", Roboto, '
        '"Noto Sans", "Helvetica Neue", Arial, sans-serif')


def _e(v):
    return html.escape(str(v))


def fit_label(label, max_px, font_size=13):
    """Fit a chart label into max_px of the page sans at font_size.

    The sans stack averages ~0.53em per glyph for mixed-case text.
    Labels
    that do not fit are cut at a word boundary and given an ellipsis;
    the caller adds a <title> with the full text. (Before this, the
    longest category name — 'Airdropped Tokens by NFT Projects' —
    ran off the left edge of the SVG and was clipped.)"""
    budget = int(max_px / (font_size * 0.53))
    if len(label) <= budget:
        return label
    cut = label[:budget - 1]
    if " " in cut:
        cut = cut.rsplit(" ", 1)[0]
    return cut + "…"


def hbar_chart(items, unit="%"):
    """items: list of (label, value) sorted as they should appear,
    largest first. Returns an SVG string."""
    if not items:
        return "<p class='muted'>No data.</p>"
    plot_w = W - LABEL_W - VALUE_W
    zero_x = LABEL_W + plot_w / 2
    max_abs = max(abs(v) for _, v in items) or 1.0
    height = TOP_PAD * 2 + len(items) * (BAR_H + GAP) - GAP
    out = [f"<svg viewBox='0 0 {W} {height}' width='100%' "
           f"role='img' xmlns='http://www.w3.org/2000/svg'>"]
    # full-width track behind every row + quarter gridlines
    out.append(f"<rect x='{LABEL_W}' y='0' width='{plot_w}' "
               f"height='{height}' fill='{TRACK}'/>")
    for gx in (LABEL_W + plot_w * 0.25, LABEL_W + plot_w * 0.75):
        out.append(f"<line x1='{gx:.0f}' y1='0' x2='{gx:.0f}' "
                   f"y2='{height}' stroke='{GRID}' stroke-width='1'/>")
    y = TOP_PAD
    for label, v in items:
        bw = abs(v) / max_abs * (plot_w / 2)
        x = zero_x if v >= 0 else zero_x - bw
        color = POS if v >= 0 else NEG
        shown = fit_label(label, LABEL_W - 14)
        title = (f"<title>{_e(label)}</title>" if shown != label
                 else "")
        out.append(
            f"<text x='{LABEL_W - 10}' y='{y + BAR_H * 0.71:.0f}' "
            f"text-anchor='end' font-size='13' fill='{TEXT}' "
            f"font-family='{FONT}'>{title}{_e(shown)}</text>")
        out.append(
            f"<rect x='{x:.1f}' y='{y}' width='{max(bw, 2):.1f}' "
            f"height='{BAR_H}' fill='{color}' rx='4'/>")
        vx = zero_x + bw + 7 if v >= 0 else zero_x - bw - 7
        anchor = "start" if v >= 0 else "end"
        out.append(
            f"<text x='{vx:.1f}' y='{y + BAR_H * 0.71:.0f}' "
            f"text-anchor='{anchor}' font-size='13' font-weight='bold' "
            f"fill='{TEXT}' "
            f"style='font-variant-numeric: tabular-nums' "
            f"font-family='{FONT}'>{v:+.1f}{unit}</text>")
        y += BAR_H + GAP
    out.append(f"<line x1='{zero_x:.0f}' y1='0' x2='{zero_x:.0f}' "
               f"y2='{height}' stroke='{AXIS}' stroke-width='1.5'/>")
    out.append("</svg>")
    return "".join(out)


# ---------------------------------------------------------------------
# MoneyMap — a squarified treemap of CoinGecko categories.
# Block AREA is the category's market cap; block COLOUR is its 24h
# market-cap change (green up / red down, deeper = bigger move, the
# scale capping at a 10% move). It maps market-cap share and 24h
# movement only — no order-flow or trading-flow data is involved.
# ---------------------------------------------------------------------

MM_W = 720
MM_H = 440
MM_PAPER = "#ffffff"


def _mm_fill(change):
    if change is None:
        return AXIS, 0.25
    t = min(abs(change) / 10.0, 1.0)
    return (POS if change >= 0 else NEG), 0.16 + 0.56 * t


def _squarify(items, x, y, w, h, rects):
    """items carry 'area' pre-scaled so they sum to w*h of the top
    call. Appends (item, x, y, w, h) tuples to rects."""
    if not items or w <= 0 or h <= 0:
        return
    if len(items) == 1:
        rects.append((items[0], x, y, w, h))
        return
    vertical = w >= h
    side = h if vertical else w

    def worst(row):
        s = sum(i["area"] for i in row)
        if s <= 0:
            return float("inf")
        mx = max(i["area"] for i in row)
        mn = min(i["area"] for i in row)
        return max(side * side * mx / (s * s),
                   (s * s) / (side * side * mn))

    row, rest = [items[0]], list(items[1:])
    while rest and worst(row + [rest[0]]) <= worst(row):
        row.append(rest.pop(0))
    row_area = sum(i["area"] for i in row)
    if vertical:
        band = row_area / h
        cy = y
        for it in row:
            ih = it["area"] / band
            rects.append((it, x, cy, band, ih))
            cy += ih
        _squarify(rest, x + band, y, w - band, h, rects)
    else:
        band = row_area / w
        cx = x
        for it in row:
            iw = it["area"] / band
            rects.append((it, cx, y, iw, band))
            cx += iw
        _squarify(rest, x, y + band, w, h - band, rects)


def moneymap_svg(blocks):
    """blocks: dicts with name, market_cap, change_24h, value_text
    (preformatted market cap). Returns an SVG string."""
    blocks = [b for b in blocks if (b.get("market_cap") or 0) > 0]
    if not blocks:
        return "<p class='muted'>No data.</p>"
    total = sum(b["market_cap"] for b in blocks)
    scale = (MM_W * MM_H) / total
    items = [dict(b, area=b["market_cap"] * scale) for b in blocks]
    items.sort(key=lambda i: i["area"], reverse=True)
    rects = []
    _squarify(items, 0, 0, MM_W, MM_H, rects)
    out = [f"<svg viewBox='0 0 {MM_W} {MM_H}' width='100%' "
           f"role='img' xmlns='http://www.w3.org/2000/svg'>"]
    for it, x, y, w, h in rects:
        fill, op = _mm_fill(it.get("change_24h"))
        chg = it.get("change_24h")
        chg_txt = "n/a" if chg is None else f"{chg:+.1f}%"
        out.append(
            f"<rect x='{x:.1f}' y='{y:.1f}' width='{max(w, 0):.1f}' "
            f"height='{max(h, 0):.1f}' fill='{fill}' "
            f"fill-opacity='{op:.2f}' stroke='{MM_PAPER}' "
            f"stroke-width='2' rx='6'>"
            f"<title>{_e(it['name'])} — market cap "
            f"{_e(it['value_text'])}, {chg_txt} in 24h</title></rect>")
        if w >= 118 and h >= 42:
            name = fit_label(it["name"], w - 14, font_size=12)
            out.append(
                f"<text x='{x + 7:.1f}' y='{y + 17:.1f}' "
                f"font-size='12' font-weight='bold' fill='{TEXT}' "
                f"font-family='{FONT}'>{_e(name)}</text>")
            out.append(
                f"<text x='{x + 7:.1f}' y='{y + 33:.1f}' "
                f"font-size='11' fill='{TEXT}' "
                f"style='font-variant-numeric: tabular-nums' "
                f"font-family='{FONT}'>{chg_txt} · "
                f"{_e(it['value_text'])}</text>")
        elif w >= 66 and h >= 26:
            name = fit_label(it["name"], w - 10, font_size=11)
            out.append(
                f"<text x='{x + 5:.1f}' y='{y + 15:.1f}' "
                f"font-size='11' font-weight='bold' fill='{TEXT}' "
                f"font-family='{FONT}'>{_e(name)}</text>")
    out.append("</svg>")
    return "".join(out)
