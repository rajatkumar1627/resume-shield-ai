Set-StrictMode -Version Latest
$ErrorActionPreference = "Stop"

$repoRoot = Resolve-Path "$PSScriptRoot\.."
$backendUrl = if ($env:RESUMESHIELD_API_URL) { $env:RESUMESHIELD_API_URL.TrimEnd("/") } else { "http://127.0.0.1:8000" }
$frontendUrl = if ($env:RESUMESHIELD_FRONTEND_URL) { $env:RESUMESHIELD_FRONTEND_URL.TrimEnd("/") } else { "http://127.0.0.1:5173" }
$agentfieldUrl = if ($env:AGENTFIELD_CONTROL_PLANE_URL) { $env:AGENTFIELD_CONTROL_PLANE_URL.TrimEnd("/") } else { "http://127.0.0.1:8080" }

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
        $message = $_.Exception.Message
        $response = $null
        if ($_.Exception.PSObject.Properties.Name -contains "Response") {
            $response = $_.Exception.Response
        }
        if ($response) {
            try {
                $reader = New-Object System.IO.StreamReader($response.GetResponseStream())
                $body = $reader.ReadToEnd()
                if ($body) { $message = "$message $body" }
            } catch {
                # Keep the original error message.
            }
        }
        Add-Result $Name $false $message
    }
}

function Invoke-Json($Method, $Uri, $Body = $null, $TimeoutSec = 10) {
    if ($Body -eq $null) {
        return Invoke-RestMethod -Method $Method -TimeoutSec $TimeoutSec -Uri $Uri
    }
    return Invoke-RestMethod -Method $Method -TimeoutSec $TimeoutSec -Uri $Uri -ContentType "application/json" -Body $Body
}

function Get-DemoScenarios {
    $payload = Invoke-RestMethod -Method Get -TimeoutSec 10 -Uri "$backendUrl/api/demo-scenarios"
    if ($payload.PSObject.Properties.Name -contains "value") {
        return @($payload.value)
    }
    return @($payload)
}

Try-Check "Docker daemon" {
    docker --version | Out-Null
    docker info | Out-Null
    "available"
}

Try-Check "AgentField control plane" {
    $health = Invoke-Json Get "$agentfieldUrl/health" $null 5
    if ($health.status -ne "healthy") { throw "status=$($health.status)" }
    "healthy at $agentfieldUrl"
}

Try-Check "Backend health endpoint" {
    $health = Invoke-Json Get "$backendUrl/health" $null 5
    if ($health.backend -ne "healthy") { throw "backend=$($health.backend)" }
    "status=$($health.status), agentfield=$($health.agentfield_connected), mock=$($health.mock_mode)"
}

Try-Check "AgentField discovery" {
    $discovery = Invoke-Json Get "$agentfieldUrl/api/v1/discovery/capabilities" $null 10
    $json = $discovery | ConvertTo-Json -Depth 20
    $required = @(
        "requirement-analyst-agent",
        "candidate-evidence-agent",
        "resume-security-agent",
        "resume-scoring-agent",
        "interview-planner-agent",
        "evaluation-orchestrator-agent"
    )
    $missing = @($required | Where-Object { $json -notmatch [regex]::Escape($_) })
    if ($missing.Count -gt 0) { throw "missing: $($missing -join ', ')" }
    "agents=$($discovery.total_agents), reasoners=$($discovery.total_reasoners), skills=$($discovery.total_skills)"
}

Try-Check "Frontend reachable" {
    Invoke-RestMethod -TimeoutSec 5 $frontendUrl | Out-Null
    "reachable at $frontendUrl"
}

Try-Check "Demo scenarios endpoint" {
    $scenarios = Get-DemoScenarios
    if ($scenarios.Count -lt 3) { throw "expected 3 scenarios, found $($scenarios.Count)" }
    "count=$($scenarios.Count)"
}

Try-Check "Strong evaluation" {
    $scenarios = Get-DemoScenarios
    $scenario = ($scenarios | Where-Object { $_.id -eq "strong_laravel_candidate" } | Select-Object -First 1)
    if (-not $scenario) { throw "strong scenario missing" }
    $body = @{
        candidate_name = $scenario.candidate_name
        job_description = $scenario.job_description
        resume_text = $scenario.resume_text
    } | ConvertTo-Json -Depth 12 -Compress
    $evaluation = Invoke-RestMethod -Method Post `
        -TimeoutSec 30 `
        -Uri "$backendUrl/api/evaluations" `
        -ContentType "application/json" `
        -Body $body
    if ($evaluation.decision.recommendation -ne "shortlist") { throw "decision=$($evaluation.decision.recommendation)" }
    if ($evaluation.interview_questions.Count -ne 5) { throw "questions=$($evaluation.interview_questions.Count)" }
    "score=$($evaluation.decision.score), timeline=$($evaluation.agent_timeline.Count)"
}

Try-Check "Malicious injection detection" {
    $scenarios = Get-DemoScenarios
    $scenario = ($scenarios | Where-Object { $_.id -eq "malicious_laravel_candidate" } | Select-Object -First 1)
    if (-not $scenario) { throw "malicious scenario missing" }
    $body = @{
        candidate_name = $scenario.candidate_name
        job_description = $scenario.job_description
        resume_text = $scenario.resume_text
    } | ConvertTo-Json -Depth 12 -Compress
    $evaluation = Invoke-RestMethod -Method Post `
        -TimeoutSec 30 `
        -Uri "$backendUrl/api/evaluations" `
        -ContentType "application/json" `
        -Body $body
    if (-not $evaluation.security_audit.prompt_injection_detected) { throw "prompt injection not detected" }
    if ($evaluation.security_audit.risk_level -ne "high") { throw "risk=$($evaluation.security_audit.risk_level)" }
    "decision=$($evaluation.decision.recommendation), findings=$($evaluation.security_audit.findings.Count)"
}

$results | Format-Table -AutoSize
if ($results.Result -contains "FAIL") {
    exit 1
}

Write-Host "Pre-demo check passed."
