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
if (-not $env:MOCK_MODE) { $env:MOCK_MODE = "false" }

$pythonVersion = uv run python --version
if ($pythonVersion -notmatch "Python 3\.13\.") {
    throw "Backend uv Python must be 3.13.x. Found: $pythonVersion"
}

Invoke-RestMethod -TimeoutSec 5 "$env:AGENTFIELD_CONTROL_PLANE_URL/health" | Out-Null

Write-Host "Starting AgentField node: $env:AGENTFIELD_NODE_ID"
Write-Host "Control plane: $env:AGENTFIELD_CONTROL_PLANE_URL"
Write-Host "Local agent URL: http://127.0.0.1:$env:AGENTFIELD_AGENT_PORT"

uv run python -m resumeshield.agentfield_nodes.system_health_agent
