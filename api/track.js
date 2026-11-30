// Vercel serverless function: GET /api/track?track=EE123456789AU
// Node, no dependencies, no database, no API key.
// Same honest rules as the PHP version: validate, one polite fetch,
// abort on 403/429/challenge, never invent a timeline.
// AusPost's page at https://auspost.com.au/mypost/track/details/{NUMBER}
// is JS-rendered, so a plain fetch normally returns almost no content,
// not a timeline.
module.exports = async function handler(req, res) {
  const track = String(req.query.track || '').replace(/\s+/g, '').toUpperCase();
  const fallbacks = {
    official: 'https://auspost.com.au/mypost/track/details/' + encodeURIComponent(track),
    track17: 'https://t.17track.net/en#nums=' + encodeURIComponent(track),
    parcelmonitor: 'https://www.parcelmonitor.com/track-australia-post/',
  };
  const send = (obj) => res.status(200).json({ ...obj, fallbacks });

  if (!/^[A-Z]{2}[0-9]{9}AU$|^[A-Z]{2}[0-9]{9}[A-Z]{2}$|^[A-Z]{2}[0-9]{9}[A-Z]$|^[0-9]{2}[A-Z]{3}[0-9]{18}$|^[0-9]{23}$|^[A-Z0-9]{23}$|^[A-Z0-9]{12}$/.test(track)) {
    return send({ code: 'invalid', label: 'Invalid tracking number', message: "That tracking number doesn't look right. Copy it straight from your shipping email or parcel label." });
  }

  let httpStatus = 0;
  let body = '';
  try {
    const controller = new AbortController();
    const timer = setTimeout(() => controller.abort(), 15000);
    const r = await fetch('https://auspost.com.au/mypost/track/details/' + encodeURIComponent(track), {
      signal: controller.signal,
      headers: { 'User-Agent': 'AusPostTrackingPrototype/0.1 (Vercel test; rate-limited)', Accept: 'text/html,application/json' },
    });
    clearTimeout(timer);
    httpStatus = r.status;
    body = await r.text();
  } catch (e) {
    return send({ code: 'error', label: 'Could not reach AusPost', message: 'The live fetch failed. Try the official tracker or a multi-carrier tool below.' });
  }

  if (httpStatus === 403 || httpStatus === 429 || body.slice(0, 2000).toLowerCase().includes('captcha')) {
    return send({ code: 'blocked', label: 'Blocked / rate-limited by AusPost', message: "AusPost's site challenged this request. Stopping here instead of retrying — try the official tracker or a multi-carrier tool below." });
  }

  return send({
    code: 'not_found_or_unparseable',
    label: "Not in AusPost's system yet (prototype)",
    message: 'No parseable timeline returned. This may be a brand-new label, still waiting for its first scan, a different carrier\'s number, or — most likely here — the JavaScript-rendered page that a plain server fetch cannot read. It does NOT prove the parcel does not exist. For a real timeline, use the official tracker links, or the headless-browser version (headless_track.py) on a VPS.',
  });
}
