Set-StrictMode -Version Latest
$ErrorActionPreference = "Stop"

$repoRoot = Resolve-Path "$PSScriptRoot\.."
$backend = Join-Path $repoRoot "backend"

$env:PYTHONPATH = "src"
$env:PYTHONIOENCODING = "utf-8"
$env:PYTHONUTF8 = "1"
if (-not $env:AGENTFIELD_CONTROL_PLANE_URL) { $env:AGENTFIELD_CONTROL_PLANE_URL = "http://127.0.0.1:8080" }

$agents = @(
    @{ Module = "resumeshield.agents.security_agent"; Port = 8002 },
    @{ Module = "resumeshield.agents.scoring_agent"; Port = 8003 },
    @{ Module = "resumeshield.agentfield_nodes.requirement_analyst_agent"; Port = 8008 },
    @{ Module = "resumeshield.agentfield_nodes.candidate_evidence_agent"; Port = 8005 },
    @{ Module = "resumeshield.agentfield_nodes.interview_planner_agent"; Port = 8006 },
    @{ Module = "resumeshield.agentfield_nodes.evaluation_orchestrator_agent"; Port = 8007 }
)

foreach ($agent in $agents) {
    $module = $agent.Module
    $port = $agent.Port
    $listener = Get-NetTCPConnection -LocalAddress 127.0.0.1 -LocalPort $port -State Listen -ErrorAction SilentlyContinue | Select-Object -First 1
    if ($listener) {
        Write-Host "Skipping $module; port $port is already owned by PID $($listener.OwningProcess)."
        continue
    }

    Start-Process powershell `
        -WindowStyle Hidden `
        -WorkingDirectory $backend `
        -ArgumentList @(
            "-NoExit",
            "-Command",
            "`$env:PYTHONPATH='src'; `$env:PYTHONIOENCODING='utf-8'; `$env:PYTHONUTF8='1'; uv run python -m $module"
        )
    Write-Host "Started $module on port $port"
}
