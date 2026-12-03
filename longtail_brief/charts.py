"""Inline SVG charts, built as pure Python strings — no JavaScript,
no external assets, so an issue renders identically from disk, in an
email, or on any static host.

One chart type: a diverging horizontal bar chart for signed
percentages (category rotation, top movers). Every row sits on a
full-width track so the eye reads position, not just length; labels
live in their own column, values are set in ink (never muted) at the
bar's end, and a single zero rule anchors the scale. Colours are
restrained newspaper tones — a deep green and a muted brick red.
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
AXIS = "#a2987f"
GRID = "#e9e3d3"
TRACK = "#f0ebdd"
TEXT = "#2b2620"
FONT = "Georgia, 'Times New Roman', serif"


def _e(v):
    return html.escape(str(v))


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
        out.append(
            f"<text x='{LABEL_W - 10}' y='{y + BAR_H * 0.71:.0f}' "
            f"text-anchor='end' font-size='13' fill='{TEXT}' "
            f"font-family='{FONT}'>{_e(label)}</text>")
        out.append(
            f"<rect x='{x:.1f}' y='{y}' width='{max(bw, 2):.1f}' "
            f"height='{BAR_H}' fill='{color}' rx='3'/>")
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
