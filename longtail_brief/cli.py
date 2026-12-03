"""Longtail Brief CLI: `python3 run.py [--out DIR] [--no-cache]`.

One run = one dated issue:
  out/<YYYY-MM-DD>/index.html   the issue
  out/<YYYY-MM-DD>/issue.json   the same data, machine-readable
  out/index.html                archive index, rebuilt every run
"""

import argparse
import json
import re
from pathlib import Path

from .coingecko import CoinGeckoClient
from .gather import gather
from .issue import render_index, render_issue

DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")


def run(out_dir="out", use_cache=True, cache_ttl=300):
    root = Path(__file__).resolve().parent.parent
    client = CoinGeckoClient(cache_dir=root / "cache",
                             cache_ttl=cache_ttl, use_cache=use_cache)
    issue = gather(client)

    out = Path(out_dir)
    day_dir = out / issue["date"]
    day_dir.mkdir(parents=True, exist_ok=True)
    (day_dir / "index.html").write_text(render_issue(issue))
    (day_dir / "issue.json").write_text(
        json.dumps(issue, indent=2, ensure_ascii=False, default=str))

    dates = sorted((d.name for d in out.iterdir()
                    if d.is_dir() and DATE_RE.match(d.name)
                    and (d / "index.html").exists()), reverse=True)
    (out / "index.html").write_text(render_index(dates))

    top_cat = issue["categories"]["gainers"][0] \
        if issue["categories"]["gainers"] else None
    top_mover = issue["movers"]["gainers"][0] \
        if issue["movers"]["gainers"] else None
    print(issue["weather"])
    if top_cat:
        print(f"Top category: {top_cat['name']} "
              f"{top_cat['change_24h']:+.1f}%")
    if top_mover:
        print(f"Top mover: {top_mover['symbol']} "
              f"{top_mover['pct_24h']:+.1f}%")
    print(f"Wrote {day_dir / 'index.html'} and {out / 'index.html'}")
    return issue


def main(argv=None):
    ap = argparse.ArgumentParser(
        description="Longtail Brief — one run, one dated issue.")
    ap.add_argument("--out", default="out", help="output directory")
    ap.add_argument("--no-cache", action="store_true")
    args = ap.parse_args(argv)
    run(out_dir=args.out, use_cache=not args.no_cache)


if __name__ == "__main__":
    main()
