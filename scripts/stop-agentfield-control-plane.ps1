Set-StrictMode -Version Latest
$ErrorActionPreference = "Stop"

$containerName = "agentfield-control-plane"
$existing = docker ps -a --filter "name=^/$containerName$" --format "{{.Names}}"
if ($existing -eq $containerName) {
    docker rm -f $containerName | Out-Null
    Write-Host "Stopped AgentField control plane."
} else {
    Write-Host "AgentField control plane container was not present."
}
