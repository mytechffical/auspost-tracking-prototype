# AusPost scraping prototype — test build

**Status: prototype, not a production tool.**
Built 2026-11-30 at Hasnain's go-ahead ("Prototype tool first, like GoFo"),
mirroring the GoFo prototype of 2026-11-04.

## What it is
- `index.html` — the same kind of tool UI as gofo-tracking.com: an input,
  a TRACK button, a result area, and fallback links. No login, no personal data.
  AusPost red (`#DC1928`) header, non-affiliation disclaimer on the page.
- `scraper.py` — the server-side logic that would sit behind that UI.
  It validates a number, rate-limits itself, tries AusPost's public tracking
  route, parses a status/timeline if one is returned, and otherwise returns
  a clean "not found / blocked" result with fallback links.
- `headless_track.py` — headless-browser version (Playwright) for a VPS:
  loads the real AusPost tracking page, submits the number as a visitor
  would, and reads the rendered result.
- `api/track.js` — Vercel serverless version of the same logic (Node, no deps).
- `hostinger/` — PHP version for Hostinger shared hosting (`index.php`,
  `track.php`, 15-minute file cache in `cache/`).
- It does NOT invent scan data. If AusPost returns nothing, it says so.

## Number formats accepted
- S10 international: `EE123456789AU` — 2 letters + 9 digits + `AU`
- Generic S10: `AB123456789AU`
- Domestic short: `UU123456789A` — 2 letters + 9 digits + 1 letter
- eParcel: `34FDB501344901000965000` — 2 digits + 3 letters + 18 digits
- 23-digit / 23-char consignment
- StarTrack / short: `36VJ65064757` — 12 alphanumerics

## What is proven vs. not proven yet
- PROVEN (live checks 2026-11-30): AusPost's official Shipping & Tracking
  API requires an eParcel or StarTrack contract — there is no open public
  API key for third-party tracking. The official tracking page
  (`auspost.com.au/mypost/track/details/{NUMBER}`) is JavaScript-rendered:
  a plain text fetch returns almost no content (header only). Same
  situation as GoFo's page in the GoFo prototype.
- NOT PROVEN: the exact internal API endpoint AusPost's tracking page calls,
  and whether a real parcel returns a parseable timeline through a simple
  fetch. That needs either a DevTools Network capture on a real lookup,
  or the headless-browser version run against a real number.
- NOT PROVEN with a dummy number: a dummy number can only prove the
  "not found" path. A real, preferably already-delivered, AusPost number
  is still needed to prove the "found + timeline" path.

## Hard limits built in on purpose
- Rate limit: at least 2 seconds between live fetches, plus a 15-minute
  cache per tracking number, so one popular number does not hammer AusPost.
- If AusPost returns 403, 429, a CAPTCHA/challenge page, or a bot block:
  STOP. Do not retry in a loop, do not rotate IPs to evade it, do not
  try to solve a CAPTCHA automatically. Return "blocked / try official
  tracker" with the fallback links instead.
- No bypassing logins, no personal data (names, addresses, delivery
  photos are not collected or shown), and the UI must carry a
  non-affiliation disclaimer: this is not Australia Post, not official.

## How to test it
1. Open `index.html` — the dummy-number path works offline as a demo:
   it shows the "not in system" style result and the fallback links.
2. For a live test: `python3 scraper.py EE123456789AU`
   Expect: `not_found_or_unparseable` for the dummy number (or `blocked`
   if AusPost challenges the request — that itself is a result).
3. For the real proof test: run it with a real delivered AusPost number.
   If it returns a timeline, the prototype works. If it returns `blocked`
   or an unparseable page, the endpoint in `scraper.py` needs updating
   from the browser-inspection findings, or the paid-API route is the
   reliable option.
4. Headless version: `pip install playwright && playwright install chromium`,
   then `python3 headless_track.py EE123456789AU` (see its header — the
   page flow is a best-effort mirror of the official page and has NOT
   yet been verified against a real parcel).

## If scraping proves fragile
Fall back, in this order, without changing the UI:
1. Prefilled links to the official tracker / 17TRACK / Parcel Monitor
   (what gofo-tracking.com visibly does today).
2. A paid multi-carrier API (TrackingMore / AfterShip / Ship24 / 17TRACK)
   for on-site results, if traffic justifies the monthly cost.

## Next steps (need Hasnain)
- Domain + hosting choice (Vercel like the GoFo prototype, or Hostinger).
  The Vercel zip and Hostinger zip are the deployable forms of this folder.
- A real delivered AusPost number to prove the found + timeline path.
- If that proves out, the full site: same tracker + long SEO guide in
  the gofo-tracking.com shape (what AusPost is, how to track, formats,
  statuses, delivery times, troubleshooting, FAQs), all in fresh
  original wording with a non-affiliation disclaimer.
