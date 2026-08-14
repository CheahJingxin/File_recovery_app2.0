<?php
// Spawns the desktop app in demo mode. Only ever accepts requests from
// this machine — this is a local developer convenience, not a network
// service, and it must never be exposed beyond localhost.

header('Content-Type: application/json');

function respond(bool $ok, string $message): void {
    echo json_encode(['ok' => $ok, 'message' => $message]);
    exit;
}

$remoteAddr = $_SERVER['REMOTE_ADDR'] ?? '';
if (!in_array($remoteAddr, ['127.0.0.1', '::1'], true)) {
    http_response_code(403);
    respond(false, 'Forbidden: this launcher only accepts requests from localhost.');
}

if ($_SERVER['REQUEST_METHOD'] !== 'POST') {
    http_response_code(405);
    respond(false, 'Method not allowed.');
}

$root = __DIR__;
$venvPython = $root . DIRECTORY_SEPARATOR . '.venv' . DIRECTORY_SEPARATOR . 'Scripts' . DIRECTORY_SEPARATOR . 'python.exe';
$pythonAppDir = $root . DIRECTORY_SEPARATOR . 'python';

if (!file_exists($venvPython)) {
    respond(false, "venv Python not found at $venvPython. Run: python -m venv .venv && pip install -r requirements.txt");
}
if (!is_dir($pythonAppDir)) {
    respond(false, "python/ folder not found at $pythonAppDir.");
}

// Spawn detached so the PHP request can return immediately without
// waiting for the desktop app to close.
$cmd = 'cmd /c start "" /D ' . escapeshellarg($pythonAppDir) .
       ' cmd /c "set FILE_RECOVERY_MOCK=1 && ' . escapeshellarg($venvPython) . ' -m app"';

$descriptorSpec = [
    0 => ['pipe', 'r'],
    1 => ['pipe', 'w'],
    2 => ['pipe', 'w'],
];

$process = @proc_open($cmd, $descriptorSpec, $pipes, $pythonAppDir);

if (!is_resource($process)) {
    respond(false, 'Failed to spawn the desktop app process.');
}

foreach ($pipes as $pipe) {
    if (is_resource($pipe)) {
        fclose($pipe);
    }
}
proc_close($process);

respond(true, 'Launching Phone File Recovery in demo mode. Check your taskbar for the window.');
