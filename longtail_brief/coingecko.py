"""CoinGecko API client for Longtail Brief.

Adapted from MoveScope's client (same hackathon portfolio). ALL
CoinGecko access goes through this module, and the API-key switch
lives in exactly one place: `CoinGeckoClient.__init__` reads
`COINGECKO_API_KEY` from the environment.

- Key set   -> Pro base URL (https://pro-api.coingecko.com/api/v3),
               header `x-cg-pro-api-key`.
- Key unset -> keyless public base (https://api.coingecko.com/api/v3),
               no auth header.

Keyless behaviour verified live from our VM on 2026-12-03:
`/global`, `/coins/markets`, `/coins/categories` and
`/onchain/networks/solana/new_pools` (page 1) all answer keyless.
Pool-list pagination beyond page 1 and per-address onchain endpoints
return HTTP 401 keyless — Longtail Brief only uses page 1 and says so
in every issue's data note.

Responses are cached on disk (default TTL 300 s) and throttled, so
repeated runs do not burn the shared keyless rate limit (sibling
hackathon builds fetch from the same limit). HTTP 429 is retried
with backoff. Every response is recorded in `client.sources` with
its full URL and fetch timestamp, and issues cite those sources.
"""

import hashlib
import json
import os
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

PRO_BASE = "https://pro-api.coingecko.com/api/v3"
PUBLIC_BASE = "https://api.coingecko.com/api/v3"

UA = {"User-Agent": "longtail-brief/0.1 (Long Tail hackathon, Analytics track)",
      "accept": "application/json"}


def _utcnow():
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


class CoinGeckoError(Exception):
    def __init__(self, status, url, body=""):
        super().__init__(f"HTTP {status} for {url}: {body[:200]}")
        self.status = status
        self.url = url


class CoinGeckoClient:
    def __init__(self, cache_dir=None, cache_ttl=300, use_cache=True):
        # --- the one and only API-key switch -------------------------
        self.api_key = os.environ.get("COINGECKO_API_KEY", "").strip()
        if self.api_key:
            self.base = PRO_BASE
            self._auth = {"x-cg-pro-api-key": self.api_key}
            self.min_interval = 0.35          # Analyst plan: 500 calls/min
        else:
            self.base = PUBLIC_BASE
            self._auth = {}
            self.min_interval = 2.0           # keyless: shared, be gentle
        # -------------------------------------------------------------
        self.cache_dir = Path(cache_dir) if cache_dir else None
        self.cache_ttl = cache_ttl
        self.use_cache = use_cache
        self.sources = []                     # provenance log
        self._last_call = 0.0

    # -- low level ----------------------------------------------------
    def _throttle(self):
        wait = self.min_interval - (time.time() - self._last_call)
        if wait > 0:
            time.sleep(wait)

    def _fetch(self, url):
        req = urllib.request.Request(url, headers={**UA, **self._auth})
        self._throttle()
        try:
            with urllib.request.urlopen(req, timeout=30) as r:
                body = r.read()
                status = r.status
        except urllib.error.HTTPError as e:
            raise CoinGeckoError(e.code, url, e.read().decode("utf-8", "replace"))
        finally:
            self._last_call = time.time()
        return status, json.loads(body)

    def get(self, url, source_kind="coingecko_api"):
        """GET a full URL with cache + provenance. Returns parsed JSON."""
        cache_file = None
        if self.use_cache and self.cache_dir:
            key = hashlib.sha1(url.encode()).hexdigest()
            cache_file = self.cache_dir / f"{key}.json"
            if cache_file.exists():
                age = time.time() - cache_file.stat().st_mtime
                if age < self.cache_ttl:
                    rec = json.loads(cache_file.read_text())
                    self.sources.append({**rec["source"], "from_cache": True})
                    return rec["data"]
        status, data = None, None
        for attempt in range(3):
            try:
                status, data = self._fetch(url)
                break
            except CoinGeckoError as e:
                if e.status == 429 and attempt < 2:
                    time.sleep(12 * (attempt + 1))
                    continue
                raise
        source = {"kind": source_kind, "url": url, "http_status": status,
                  "fetched_at_utc": _utcnow(), "from_cache": False}
        self.sources.append(source)
        if cache_file is not None:
            self.cache_dir.mkdir(parents=True, exist_ok=True)
            cache_file.write_text(json.dumps({"source": source, "data": data}))
        return data

    # -- CoinGecko endpoints used by Longtail Brief ----------------------
    def cg(self, path, params=None):
        qs = f"?{urllib.parse.urlencode(params)}" if params else ""
        return self.get(f"{self.base}{path}{qs}")

    def global_market(self):
        """Whole-market context (keyless OK, verified 2026-12-03)."""
        return self.cg("/global")

    def markets_top(self, per_page=250):
        """Top coins by market cap with 24h change (keyless OK)."""
        return self.cg("/coins/markets", {
            "vs_currency": "usd", "order": "market_cap_desc",
            "per_page": per_page, "page": 1,
            "price_change_percentage": "24h"})

    def categories(self):
        """All CoinGecko categories with 24h market-cap change.

        VERIFIED KEYLESS 2026-12-03: HTTP 200, fields include name,
        market_cap, market_cap_change_24h and volume_24h. This is the
        primary category route; there is no fallback in use.
        """
        return self.cg("/coins/categories")

    def new_pools(self, page=1):
        """Newest Solana pools, page 1 only (keyless OK for page 1)."""
        return self.cg("/onchain/networks/solana/new_pools", {"page": page})
