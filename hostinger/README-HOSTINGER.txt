AusPost tracking prototype — Hostinger shared hosting
====================================================

Upload the contents of hostinger/ to your Hostinger public_html
(or a subfolder). No database, no API key needed.

Files:
  index.php  — tool UI, calls track.php
  track.php  — validation, 15-min file cache, one polite fetch to
               auspost.com.au/mypost/track/details/{NUMBER}
  cache/     — writable folder for the 15-minute cache
               (keep the .htaccess inside it — it blocks web access)

Live behaviour (honest): AusPost's page is JS-rendered, so a plain
PHP fetch normally returns almost no content — expect
"not_found_or_unparseable" for most numbers, with fallback links
to the official tracker, 17TRACK and Parcel Monitor. That is the
prototype working as designed, not a bug. A real timeline needs
either the headless-browser version (headless_track.py, on a VPS)
or a paid multi-carrier API.

Not affiliated with Australia Post.
