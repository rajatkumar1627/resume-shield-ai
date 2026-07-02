param(
    [switch]$ResetFirst
)

Set-StrictMode -Version Latest
$ErrorActionPreference = "Stop"

$repoRoot = Resolve-Path "$PSScriptRoot\.."
$backend = Join-Path $repoRoot "backend"
$frontend = Join-Path $repoRoot "frontend"

function Assert-Command($Name) {
    if (-not (Get-Command $Name -ErrorAction SilentlyContinue)) {
        throw "Required command '$Name' was not found on PATH."
    }
}

function Start-Window($Title, $WorkingDirectory, $Command) {
    Start-Process powershell `
        -WindowStyle Hidden `
        -WorkingDirectory $WorkingDirectory `
        -ArgumentList @("-NoExit", "-Command", $Command) | Out-Null
    Write-Host "Started $Title"
}

function Wait-Http($Url, $Name, $TimeoutSeconds = 30) {
    $deadline = (Get-Date).AddSeconds($TimeoutSeconds)
    while ((Get-Date) -lt $deadline) {
        try {
            Invoke-RestMethod -TimeoutSec 3 $Url | Out-Null
            Write-Host "$Name ready at $Url"
            return
        } catch {
            Start-Sleep -Seconds 1
        }
    }
    throw "$Name did not become ready at $Url within $TimeoutSeconds seconds."
}

Assert-Command docker
Assert-Command uv
Assert-Command npm

if ($ResetFirst) {
    & "$PSScriptRoot\reset-demo.ps1"
}

Set-Location $repoRoot
& "$PSScriptRoot\start-agentfield-control-plane.ps1"

Set-Location $backend
$pythonVersion = uv run python --version
if ($pythonVersion -notmatch "Python 3\.13\.") {
    throw "Backend uv Python must be 3.13.x. Found: $pythonVersion"
}

Set-Location $repoRoot
& "$PSScriptRoot\run-agentfield-workflow-agents.ps1"

$healthAgentListener = Get-NetTCPConnection -LocalAddress 127.0.0.1 -LocalPort 8001 -State Listen -ErrorAction SilentlyContinue | Select-Object -First 1
if (-not $healthAgentListener) {
    Start-Window "ResumeShield system health agent" $backend "`$env:PYTHONPATH='src'; `$env:PYTHONIOENCODING='utf-8'; `$env:PYTHONUTF8='1'; `$env:AGENTFIELD_CONTROL_PLANE_URL='http://127.0.0.1:8080'; `$env:AGENTFIELD_AGENT_PORT='8001'; uv run python -m resumeshield.agentfield_nodes.system_health_agent"
} else {
    Write-Host "System health agent already listening on http://127.0.0.1:8001 (PID $($healthAgentListener.OwningProcess))"
}

$backendListener = Get-NetTCPConnection -LocalAddress 127.0.0.1 -LocalPort 8000 -State Listen -ErrorAction SilentlyContinue | Select-Object -First 1
if (-not $backendListener) {
    Start-Window "ResumeShield backend" $backend "`$env:PYTHONPATH='src'; `$env:PYTHONIOENCODING='utf-8'; `$env:PYTHONUTF8='1'; `$env:AGENTFIELD_CONTROL_PLANE_URL='http://127.0.0.1:8080'; uv run uvicorn --app-dir src resumeshield.main:app --host 127.0.0.1 --port 8000"
} else {
    Write-Host "Backend already listening on http://127.0.0.1:8000 (PID $($backendListener.OwningProcess))"
}

$frontendListener = Get-NetTCPConnection -LocalAddress 127.0.0.1 -LocalPort 5173 -State Listen -ErrorAction SilentlyContinue | Select-Object -First 1
if (-not $frontendListener) {
    Start-Window "ResumeShield frontend" $frontend "npm run dev"
} else {
    Write-Host "Frontend already listening on http://127.0.0.1:5173 (PID $($frontendListener.OwningProcess))"
}

Wait-Http "http://127.0.0.1:8080/health" "AgentField"
Wait-Http "http://127.0.0.1:8000/health" "Backend"
Wait-Http "http://127.0.0.1:5173" "Frontend"

Write-Host ""
Write-Host "ResumeShield AI is ready:"
Write-Host "  Frontend:   http://127.0.0.1:5173"
Write-Host "  Backend:    http://127.0.0.1:8000"
Write-Host "  AgentField: http://127.0.0.1:8080/ui/dashboard"
Write-Host ""
Write-Host "Run health verification:"
Write-Host "  .\scripts\pre-demo-check.ps1"
Write-Host ""
Write-Host "No secrets were printed."
