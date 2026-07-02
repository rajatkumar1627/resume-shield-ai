Set-StrictMode -Version Latest
$ErrorActionPreference = "Stop"

$repoRoot = Resolve-Path "$PSScriptRoot\.."
$backend = Join-Path $repoRoot "backend"
Set-Location $backend

$env:PYTHONPATH = "src"
$env:PYTHONIOENCODING = "utf-8"
$env:PYTHONUTF8 = "1"
if (-not $env:AGENTFIELD_CONTROL_PLANE_URL) { $env:AGENTFIELD_CONTROL_PLANE_URL = "http://127.0.0.1:8080" }
if (-not $env:AGENTFIELD_NODE_ID) { $env:AGENTFIELD_NODE_ID = "system-health-agent" }
if (-not $env:AGENTFIELD_AGENT_PORT) { $env:AGENTFIELD_AGENT_PORT = "8001" }

$pythonVersion = uv run python --version
if ($pythonVersion -notmatch "Python 3\.13\.") {
    throw "Backend uv Python must be 3.13.x. Found: $pythonVersion"
}

$listener = Get-NetTCPConnection -LocalAddress 127.0.0.1 -LocalPort 8000 -State Listen -ErrorAction SilentlyContinue | Select-Object -First 1
if ($listener) {
    $process = Get-Process -Id $listener.OwningProcess -ErrorAction SilentlyContinue
    $processName = if ($process) { $process.ProcessName } else { "unknown" }
    Write-Host "Backend already appears to be running at http://127.0.0.1:8000"
    Write-Host "Port 8000 is owned by PID $($listener.OwningProcess) ($processName)."
    exit 0
}

uv run uvicorn --app-dir src resumeshield.main:app --host 127.0.0.1 --port 8000
