<?php
// AusPost tracking logic for Hostinger shared hosting (PHP + cURL).
// No API key, no database. One polite fetch per number per 15 minutes
// (file cache in cache/), then stop on any block — no retry loop,
// no CAPTCHA solving, no IP rotation to evade a block.

define('AUSPOST_TRACK_URL', 'https://auspost.com.au/mypost/track/details/');
// NOTE: AusPost's tracking page is JS-rendered, so this PHP fetch will
// normally return almost no content, not a timeline. That is an honest
// result, not a bug to paper over. The official Shipping & Tracking API
// requires an eParcel / StarTrack contract, so there is no open API key.

function auspost_validate($n) {
    return (bool) preg_match(
        '/^[A-Z]{2}[0-9]{9}AU$|^[A-Z]{2}[0-9]{9}[A-Z]{2}$|^[A-Z]{2}[0-9]{9}[A-Z]$|^[0-9]{2}[A-Z]{3}[0-9]{18}$|^[0-9]{23}$|^[A-Z0-9]{23}$|^[A-Z0-9]{12}$/',
        $n
    );
}

function auspost_fallbacks($n) {
    return [
        'official' => 'https://auspost.com.au/mypost/track/details/' . urlencode($n),
        '17track' => 'https://t.17track.net/en#nums=' . urlencode($n),
        'parcelmonitor' => 'https://www.parcelmonitor.com/track-australia-post/',
    ];
}

function auspost_track($track) {
    if (!auspost_validate($track)) {
        return ['code' => 'invalid',
                'label' => 'Invalid tracking number',
                'message' => "That tracking number doesn't look right. Copy it straight from your shipping email or parcel label.",
                'rows' => []];
    }

    // 15-minute file cache.
    $dir = __DIR__ . '/cache';
    $file = $dir . '/' . md5($track) . '.json';
    if (is_readable($file)) {
        $cached = json_decode(file_get_contents($file), true);
        if ($cached && time() - $cached['time'] < 900) {
            $cached['result']['cached'] = true;
            return $cached['result'];
        }
    }

    $ch = curl_init(AUSPOST_TRACK_URL . urlencode($track));
    curl_setopt_array($ch, [
        CURLOPT_RETURNTRANSFER => true,
        CURLOPT_FOLLOWLOCATION => true,
        CURLOPT_TIMEOUT => 15,
        CURLOPT_USERAGENT => 'AusPostTrackingPrototype/0.1 (Hostinger test; rate-limited)',
        CURLOPT_HTTPHEADER => ['Accept: text/html,application/json'],
    ]);
    $body = curl_exec($ch);
    $http = (int) curl_getinfo($ch, CURLINFO_HTTP_CODE);
    curl_close($ch);
    if ($body === false) $body = '';

    if ($http === 403 || $http === 429 || stripos(substr($body, 0, 2000), 'captcha') !== false) {
        $result = ['code' => 'blocked',
                   'label' => 'Blocked / rate-limited by AusPost',
                   'message' => "AusPost's site challenged this request. Stopping here instead of retrying — try the official tracker or a multi-carrier tool below.",
                   'rows' => []];
    } else {
        // Best-effort parse only. AusPost's JS-rendered page contains
        // no timeline in a plain fetch, so an empty result is expected
        // here — it must NOT be faked.
        $result = ['code' => 'not_found_or_unparseable',
                   'label' => 'Not in AusPost\'s system yet (prototype)',
                   'message' => 'No parseable timeline returned. This may be a brand-new label, still waiting for its first scan, a different carrier\'s number, or — most likely on shared hosting — the JavaScript-rendered page that a plain PHP fetch cannot read. It does NOT prove the parcel does not exist. For a real timeline, use the official tracker links below, or the headless-browser version (headless_track.py) on a VPS.',
                   'rows' => []];
    }

    if (is_dir($dir) && is_writable($dir)) {
        @file_put_contents($file, json_encode(['time' => time(), 'result' => $result]));
    }
    return $result;
}
