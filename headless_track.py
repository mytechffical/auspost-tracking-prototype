#!/usr/bin/env python3
"""
AusPost headless-browser prototype v2 — 2026-11-30.
Mirrors the GoFo headless prototype (2026-11-04).

Why this exists (v1 problem):
  AusPost's tracking page at
  https://auspost.com.au/mypost/track/details/{NUMBER}
  is a JavaScript-rendered app. Its first HTML load renders almost
  nothing, and the result only appears after client-side JS runs.
  A plain server fetch (scraper.py v1) therefore cannot return a
  timeline. This v2 loads the real page in a headless browser,
  submits the number exactly as a visitor would, and reads the
  rendered result.

What it does, step by step:
  1. Validates the number (same rules as scraper.py).
  2. Opens https://auspost.com.au/mypost/track/search in headless Chromium.
  3. Dismisses the cookie banner if present.
  4. Fills the tracking input and submits.
  5. Waits for the result / "no results" state.
  6. Returns JSON. No result text = not_found (a dummy number can
     only prove this path, never a timeline).

Hard rules — do not remove these:
  - ONE number per run, no loops, no bulk lookup.
  - If a CAPTCHA, bot challenge, 403/429, or access-denied page
    appears: abort immediately, return "blocked". No retry loop,
    no auto CAPTCHA solving, no IP rotation to evade it.
  - No login, no personal data. Do not store names, addresses,
    or delivery photos if they ever appear.
  - The site using this must carry a non-affiliation disclaimer:
    not Australia Post, not official.

SETUP (run once, on the machine that will run it):
    pip install playwright
    playwright install chromium

USAGE:
    python3 headless_track.py EE123456789AU
    python3 headless_track.py EE123456789AU --visible   # headed, for debugging only

STATUS, honestly:
  The official page was verified as JS-rendered on 2026-11-30 (plain
  fetch returns header only). The form flow in this script is a
  best-effort mirror and has NOT yet been run against a REAL delivered
  parcel — that still needs a real AusPost number. A dummy number can
  only prove the not_found path, never a timeline.
"""

import argparse
import json
import re
import sys

TRACK_URL = "https://auspost.com.au/mypost/track/search"
FALLBACKS = {
    "official": "https://auspost.com.au/mypost/track/details/{number}",
    "17track": "https://t.17track.net/en#nums={number}",
    "parcelmonitor": "https://www.parcelmonitor.com/track-australia-post/",
}

NUMBER_RE = re.compile(
    r"^[A-Z]{2}[0-9]{9}AU$"
    r"|^[A-Z]{2}[0-9]{9}[A-Z]{2}$"
    r"|^[A-Z]{2}[0-9]{9}[A-Z]$"
    r"|^[0-9]{2}[A-Z]{3}[0-9]{18}$"
    r"|^[0-9]{23}$"
    r"|^[A-Z0-9]{23}$"
    r"|^[A-Z0-9]{12}$"
)


def validate(number: str) -> str:
    cleaned = re.sub(r"\s+", "", number or "").upper()
    if not NUMBER_RE.match(cleaned):
        raise ValueError(
            "That tracking number doesn't look right. "
            "Copy it straight from your shipping email or parcel label."
        )
    return cleaned


def track(number: str, visible: bool = False) -> dict:
    from playwright.sync_api import sync_playwright

    number = validate(number)
    fallbacks = {k: v.format(number=number) for k, v in FALLBACKS.items()}

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=not visible)
        try:
            page = browser.new_page(
                user_agent=(
                    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                    "AppleWebKit/537.36 (KHTML, like Gecko) "
                    "Chrome/126.0 Safari/537.36"
                )
            )
            page.goto(TRACK_URL, wait_until="domcontentloaded", timeout=30000)
            page.wait_for_timeout(3000)  # JS app renders client-side

            body_text = page.inner_text("body") if page.locator("body").count() else ""
            lowered = body_text.lower()
            if any(w in lowered for w in ("captcha", "verify you are human",
                                         "access denied", "are you a robot")):
                return {"ok": False, "code": "blocked",
                        "message": "AusPost showed a challenge/block page. Stopping here.",
                        "fallbacks": fallbacks}

            # Cookie banner: accept/reject if offered, ignore if absent.
            for label in ("Accept all", "Accept All", "Reject All", "Decline"):
                btn = page.get_by_role("button", name=label)
                if btn.count():
                    try:
                        btn.first.click(timeout=3000)
                        page.wait_for_timeout(1000)
                    except Exception:
                        pass
                    break

            # Direct details URL is the most reliable entry point.
            page.goto(
                f"https://auspost.com.au/mypost/track/details/{number}",
                wait_until="domcontentloaded", timeout=30000,
            )
            page.wait_for_timeout(5000)

            page_text = page.inner_text("body")
            lowered = page_text.lower()
            if any(w in lowered for w in ("captcha", "verify you are human",
                                         "access denied", "are you a robot")):
                return {"ok": False, "code": "blocked",
                        "message": "AusPost showed a challenge/block page. Stopping here.",
                        "fallbacks": fallbacks}

            # A real result shows tracking events; a dummy shows a
            # no-results / not-found message. Only report text we
            # actually saw — never invent events.
            if any(w in lowered for w in ("no results", "not found",
                                         "couldn't find", "could not find",
                                         "no tracking information")):
                return {"ok": False, "code": "not_found",
                        "message": (
                            "AusPost returned no record for this number. "
                            "It may be a brand-new label, still waiting for "
                            "its first scan, or a different carrier's number."
                        ),
                        "fallbacks": fallbacks}

            return {"ok": True, "code": "found_unparsed",
                    "tracking_number": number,
                    "summary": page_text[:1000],
                    "message": (
                        "The page rendered text, but this prototype does "
                        "not yet parse AusPost's event layout — the raw "
                        "text is returned above for inspection, and the "
                        "selectors need updating from a real parcel."
                    ),
                    "fallbacks": fallbacks}
        finally:
            browser.close()


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("number")
    ap.add_argument("--visible", action="store_true")
    args = ap.parse_args()
    try:
        print(json.dumps(track(args.number, visible=args.visible), indent=2))
    except ValueError as e:
        print(json.dumps({"ok": False, "code": "invalid", "message": str(e)}, indent=2))
        return 2
    except Exception as e:
        print(json.dumps({"ok": False, "code": "error", "message": str(e)}, indent=2))
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
