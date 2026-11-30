<?php
// AusPost tracking prototype — Hostinger entry point.
// Serves the tool UI and calls track.php for a live lookup.
// Not affiliated with Australia Post.
require_once __DIR__ . '/track.php';
$track = isset($_GET['track']) ? strtoupper(preg_replace('/\s+/', '', $_GET['track'])) : '';
$result = null;
if ($track !== '') {
    $result = auspost_track($track);
    $result['fallbacks'] = auspost_fallbacks($track);
}
?>
<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>AusPost Tracking Prototype — Test Build</title>
<style>
  body { font-family: system-ui, sans-serif; max-width: 640px; margin: 2rem auto; padding: 0 1rem; }
  header { background: #DC1928; color: #fff; padding: 1rem; border-radius: 8px; }
  form { display: flex; gap: .5rem; margin: 1.5rem 0; }
  input { flex: 1; padding: .75rem; font-size: 1rem; text-transform: uppercase; }
  button { background: #DC1928; color: #fff; border: 0; padding: .75rem 1.25rem; font-size: 1rem; cursor: pointer; }
  #result { border: 1px solid #ddd; border-radius: 8px; padding: 1rem; }
  .small { color: #555; font-size: .9rem; }
</style>
</head>
<body>
<header><h1>AusPost Tracking</h1><p>Prototype test build — not affiliated with Australia Post.</p></header>
<p>Enter your Australia Post tracking number (article ID) below.</p>
<form method="get">
  <input name="track" required placeholder="e.g. EE123456789AU" value="<?php echo htmlspecialchars($track); ?>">
  <button type="submit">TRACK</button>
</form>
<?php if ($result): ?>
<div id="result">
  <h2>Tracking result for <?php echo htmlspecialchars($track); ?></h2>
  <p><strong><?php echo htmlspecialchars($result['label']); ?></strong></p>
  <p><?php echo htmlspecialchars($result['message']); ?></p>
  <p>Try:
    <a href="<?php echo htmlspecialchars($result['fallbacks']['official']); ?>">Official AusPost tracker</a> ·
    <a href="<?php echo htmlspecialchars($result['fallbacks']['17track']); ?>">17TRACK</a> ·
    <a href="<?php echo htmlspecialchars($result['fallbacks']['parcelmonitor']); ?>">Parcel Monitor</a>
  </p>
</div>
<?php endif; ?>
<p class="small">Prototype — it never invents scan data. If AusPost blocks the live fetch, it says so and points you to the official tracker instead.</p>
</body>
</html>
