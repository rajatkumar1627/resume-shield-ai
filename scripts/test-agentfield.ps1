Set-StrictMode -Version Latest
$ErrorActionPreference = "Stop"

$results = New-Object System.Collections.Generic.List[object]

function Add-Result($Name, $Passed, $Detail) {
    $results.Add([pscustomobject]@{
        Check = $Name
        Result = if ($Passed) { "PASS" } else { "FAIL" }
        Detail = $Detail
    })
}

function Try-Check($Name, [scriptblock]$Block) {
    try {
        $detail = & $Block
        Add-Result $Name $true $detail
    } catch {
        Add-Result $Name $false $_.Exception.Message
    }
}

Try-Check "Docker CLI" { docker --version }
Try-Check "Docker daemon" { docker info | Out-Null; "daemon available" }
Try-Check "Control plane health" {
    $health = Invoke-RestMethod -TimeoutSec 5 http://127.0.0.1:8080/health
    "status=$($health.status)"
}
Try-Check "Agent discovery" {
    $discovery = Invoke-RestMethod -TimeoutSec 5 http://127.0.0.1:8080/api/v1/discovery/capabilities
    if (($discovery | ConvertTo-Json -Depth 20) -notmatch "system-health-agent") {
        throw "system-health-agent not discovered"
    }
    "agents=$($discovery.total_agents), skills=$($discovery.total_skills)"
}
Try-Check "AgentField execution" {
    $body = @{ input = @{} } | ConvertTo-Json -Depth 5 -Compress
    $response = Invoke-RestMethod -TimeoutSec 15 -Method Post `
        -Uri http://127.0.0.1:8080/api/v1/execute/system-health-agent.health_check `
        -ContentType "application/json" `
        -Body $body
    if ($response.status -ne "succeeded") {
        throw "execution status was $($response.status)"
    }
    "execution_id=$($response.execution_id)"
}
Try-Check "FastAPI health" {
    $health = Invoke-RestMethod -TimeoutSec 5 http://127.0.0.1:8000/health
    if (-not $health.agentfield.connected) {
        throw "backend says AgentField is disconnected"
    }
    "status=$($health.status)"
}
Try-Check "FastAPI proxy" {
    $response = Invoke-RestMethod -TimeoutSec 15 -Method Post `
        -Uri http://127.0.0.1:8000/agents/system-health-agent/skills/health_check `
        -ContentType "application/json" `
        -Body "{}"
    "execution_id=$($response.agentfield_response.execution_id)"
}

$results | Format-Table -AutoSize
if ($results.Result -contains "FAIL") {
    exit 1
}
