Set-StrictMode -Version Latest
$ErrorActionPreference = "Stop"

if (-not $env:RESUMESHIELD_API_URL) {
    $env:RESUMESHIELD_API_URL = "http://127.0.0.1:8000"
}

$baseUrl = $env:RESUMESHIELD_API_URL.TrimEnd("/")
$scenarios = Invoke-RestMethod -TimeoutSec 10 "$baseUrl/api/demo-scenarios"

if ($scenarios.Count -lt 3) {
    throw "Expected at least three demo scenarios. Found $($scenarios.Count)."
}

$results = New-Object System.Collections.Generic.List[object]

foreach ($scenario in $scenarios) {
    $body = @{
        candidate_name = $scenario.candidate_name
        job_description = $scenario.job_description
        resume_text = $scenario.resume_text
    } | ConvertTo-Json -Depth 10 -Compress

    $evaluation = Invoke-RestMethod -TimeoutSec 30 `
        -Method Post `
        -Uri "$baseUrl/api/evaluations" `
        -ContentType "application/json" `
        -Body $body

    $results.Add([pscustomobject]@{
        Candidate = $evaluation.candidate_name
        EvaluationId = $evaluation.evaluation_id
        Decision = $evaluation.decision.recommendation
        Score = $evaluation.decision.score
        Questions = $evaluation.interview_questions.Count
        TimelineSteps = $evaluation.agent_timeline.Count
        MockMode = $evaluation.mock_mode
    })
}

$results | Format-Table -AutoSize
