<?php
// Landing page served under XAMPP's htdocs. Checks that the venv Python
// and the app/ folder exist, then offers a button that POSTs to launch.php
// to spawn the desktop app in demo mode.

$root = __DIR__;
$venvPython = $root . DIRECTORY_SEPARATOR . '.venv' . DIRECTORY_SEPARATOR . 'Scripts' . DIRECTORY_SEPARATOR . 'python.exe';
$pythonAppDir = $root . DIRECTORY_SEPARATOR . 'python';

$checks = [
    'venv Python found (' . $venvPython . ')' => file_exists($venvPython),
    'python/ app folder found' => is_dir($pythonAppDir),
    'python/app/__main__.py found' => file_exists($pythonAppDir . DIRECTORY_SEPARATOR . 'app' . DIRECTORY_SEPARATOR . '__main__.py'),
];

$allOk = !in_array(false, $checks, true);
?>
<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8" />
<title>Phone File Recovery — Launcher</title>
<link rel="stylesheet" href="web/style.css" />
</head>
<body>
<div class="card">
  <p class="brand">Phone File Recovery</p>
  <p class="subtitle">Local desktop app launcher (demo mode)</p>

  <ul class="status-list">
    <?php foreach ($checks as $label => $ok): ?>
      <li><span class="dot <?php echo $ok ? 'ok' : 'fail'; ?>"></span><?php echo htmlspecialchars($label); ?></li>
    <?php endforeach; ?>
  </ul>

  <button id="launchBtn" <?php echo $allOk ? '' : 'disabled'; ?>>
    <?php echo $allOk ? 'Launch desktop app (Demo mode)' : 'Setup incomplete — see checks above'; ?>
  </button>

  <div id="result"></div>

  <p class="hint">
    This launches <code>python -m app</code> from the <code>python/</code> folder with
    <code>FILE_RECOVERY_MOCK=1</code>, so no phone or native build is required.
    Only requests from this machine (127.0.0.1 / ::1) are accepted.
  </p>
</div>

<script>
document.getElementById('launchBtn').addEventListener('click', async () => {
  const btn = document.getElementById('launchBtn');
  const result = document.getElementById('result');
  btn.disabled = true;
  btn.textContent = 'Launching…';

  try {
    const res = await fetch('launch.php', { method: 'POST' });
    const data = await res.json();

    result.className = data.ok ? 'ok' : 'fail';
    result.textContent = data.message;
  } catch (err) {
    result.className = 'fail';
    result.textContent = 'Request failed: ' + err.message;
  } finally {
    btn.disabled = false;
    btn.textContent = 'Launch desktop app (Demo mode)';
  }
});
</script>
</body>
</html>
