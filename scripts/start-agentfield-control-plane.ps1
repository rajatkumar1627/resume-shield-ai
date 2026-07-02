Set-StrictMode -Version Latest
$ErrorActionPreference = "Stop"

$containerName = "agentfield-control-plane"
$controlPlaneUrl = "http://127.0.0.1:8080"

docker --version | Out-Null
docker info | Out-Null

$existing = docker ps -a --filter "name=^/$containerName$" --format "{{.Names}}"
if ($existing -eq $containerName) {
    $running = docker ps --filter "name=^/$containerName$" --format "{{.Names}}"
    if ($running -eq $containerName) {
        Write-Host "AgentField control plane already running at $controlPlaneUrl"
        exit 0
    }
    docker rm $containerName | Out-Null
}

docker run -d `
    --name $containerName `
    -p 8080:8080 `
    -e AGENTFIELD_INSECURE_DISABLE_AUTH=true `
    agentfield/control-plane:latest | Out-Null

Start-Sleep -Seconds 3
$health = Invoke-RestMethod -TimeoutSec 5 "$controlPlaneUrl/health"
Write-Host "AgentField control plane started at $controlPlaneUrl"
Write-Host "Health status: $($health.status)"
