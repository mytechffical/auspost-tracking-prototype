#!/usr/bin/env python3
"""
AusPost scraping prototype — test build, 2026-11-30.
Mirrors the GoFo prototype (2026-11-04), adapted for Australia Post.

Reads AusPost's PUBLIC tracking route for a user-supplied tracking
number (article ID) and returns a normalised result. It never invents
scan data.

Hard rules (see README.md):
- Rate-limited + cached. One live fetch per number per 15 minutes.
- On 403 / 429 / CAPTCHA / bot-challenge: stop, return "blocked".
  No retries in a loop, no IP rotation to evade, no auto CAPTCHA solving.
- No login, no personal data collection.

USAGE:
    python3 scraper.py EE123456789AU

NOTE ON THE ENDPOINT:
AusPost's tracking page at
https://auspost.com.au/mypost/track/details/{NUMBER}
is JavaScript-rendered — a plain text fetch returns almost no content
(verified 2026-11-30: the fetched page had only the site header).
The official Shipping & Tracking API is NOT open: it requires an
eParcel or StarTrack contract, so there is no public API key route
for a third-party tracker. Until a stable internal JSON endpoint is
found (via DevTools Network on a real tracking lookup) or the
headless version is used, this prototype honestly reports
"unparseable" rather than faking a timeline.
"""

import json
import re
import sys
import time
import urllib.request
import urllib.error

OFFICIAL_TRACK_URL = "https://auspost.com.au/mypost/track/details/{number}"
FALLBACKS = {
    "official": "https://auspost.com.au/mypost/track/details/{number}",
    "17track": "https://t.17track.net/en#nums={number}",
    "parcelmonitor": "https://www.parcelmonitor.com/track-australia-post/",
}

# In-memory cache: number -> (timestamp, result). 15 minutes.
_CACHE = {}
_CACHE_TTL = 15 * 60
_LAST_FETCH = 0.0
_MIN_INTERVAL = 2.0  # seconds between live fetches, minimum

NUMBER_RE = re.compile(
    r"^[A-Z]{2}[0-9]{9}AU$"          # S10 international, e.g. EE123456789AU
    r"|^[A-Z]{2}[0-9]{9}[A-Z]{2}$"   # generic S10, e.g. AB123456789AU
    r"|^[A-Z]{2}[0-9]{9}[A-Z]$"      # domestic, e.g. UU123456789A
    r"|^[0-9]{2}[A-Z]{3}[0-9]{18}$"  # eParcel, e.g. 34FDB501344901000965000
    r"|^[0-9]{23}$"                  # 23-digit consignment
    r"|^[A-Z0-9]{23}$"               # 23-char eParcel / Parcel Post
    r"|^[A-Z0-9]{12}$"               # StarTrack / short, e.g. 36VJ65064757
)


def validate(number: str) -> str:
    cleaned = re.sub(r"\s+", "", number or "").upper()
    if not NUMBER_RE.match(cleaned):
        raise ValueError(
            "That tracking number doesn't look right. "
            "Copy it straight from your shipping email or parcel label."
        )
    return cleaned


def _rate_limit_wait():
    global _LAST_FETCH
    wait = _MIN_INTERVAL - (time.time() - _LAST_FETCH)
    if wait > 0:
        time.sleep(wait)
    _LAST_FETCH = time.time()


def _fetch_official_page(number: str):
    """One polite fetch of AusPost's public tracking page.

    Returns (status, body) where status is an HTTP code or 'challenge'.
    This is intentionally a plain request: if AusPost challenges it, we
    report that instead of trying to look like a browser session.
    """
    _rate_limit_wait()
    url = OFFICIAL_TRACK_URL.format(number=number)
    req = urllib.request.Request(
        url,
        headers={
            "User-Agent": "AusPostScraperPrototype/0.1 (test build; rate-limited)",
            "Accept": "text/html,application/json",
        },
    )
    try:
        with urllib.request.urlopen(req, timeout=15) as resp:
            return resp.status, resp.read().decode("utf-8", "ignore")
    except urllib.error.HTTPError as e:
        return e.code, ""
    except Exception as e:  # network error, timeout, etc.
        return "error", str(e)


def _parse_timeline(body: str):
    """Best-effort parse. Returns a list of events or [].

    Deliberately conservative: only returns events it can actually
    recognise. An empty list means 'no parseable timeline', not
    'no parcel'.
    """
    # Placeholder for the endpoint discovered by browser inspection.
    # Real AusPost timeline JSON/HTML selectors go here once verified
    # against a REAL tracking number, never against a dummy one.
    return []


def track(number: str) -> dict:
    try:
        number = validate(number)
    except ValueError as e:
        return {"ok": False, "code": "invalid", "message": str(e)}

    now = time.time()
    if number in _CACHE and now - _CACHE[number][0] < _CACHE_TTL:
        return _CACHE[number][1]

    status, body = _fetch_official_page(number)

    if status in (403, 429) or "captcha" in body.lower()[:2000]:
        result = {
            "ok": False,
            "code": "blocked",
            "message": (
                "AusPost's site challenged this request (block / rate limit). "
                "Stopping here instead of retrying — try the official "
                "tracker or a multi-carrier tool below."
            ),
        }
    else:
        events = _parse_timeline(body)
        if events:
            result = {
                "ok": True,
                "code": "found",
                "tracking_number": number,
                "events": events,
            }
        else:
            result = {
                "ok": False,
                "code": "not_found_or_unparseable",
                "message": (
                    "No parseable timeline returned. This may be a "
                    "brand-new label, still waiting for its first scan, "
                    "a different carrier's number, or a page format this "
                    "prototype does not yet parse. It does NOT prove the "
                    "parcel does not exist."
                ),
            }

    result["fallbacks"] = {
        k: v.format(number=number) for k, v in FALLBACKS.items()
    }
    _CACHE[number] = (now, result)
    return result


if __name__ == "__main__":
    if len(sys.argv) != 2:
        print("Usage: python3 scraper.py <tracking-number>")
        sys.exit(2)
    print(json.dumps(track(sys.argv[1]), indent=2))
