Set-StrictMode -Version Latest
$ErrorActionPreference = "Stop"

$repoRoot = Resolve-Path "$PSScriptRoot\.."
Set-Location $repoRoot

Write-Host "Repository: $repoRoot"
python --version
py -0p
uv --version
uv python list
node --version
npm --version
docker --version
docker compose version
docker info | Out-Null
Get-Command docker -ErrorAction Stop | Format-List
Get-Service *docker* -ErrorAction SilentlyContinue | Format-Table -AutoSize

Write-Host "Environment check complete."
