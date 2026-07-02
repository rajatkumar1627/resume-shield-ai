Set-StrictMode -Version Latest
$ErrorActionPreference = "Stop"

$ports = @(8000, 8001, 8002, 8003, 8005, 8006, 8007, 8008, 5173)
$targets = @()

foreach ($port in $ports) {
    $listeners = Get-NetTCPConnection -LocalPort $port -State Listen -ErrorAction SilentlyContinue
    foreach ($listener in $listeners) {
        if ($listener.OwningProcess -and ($targets -notcontains $listener.OwningProcess)) {
            $targets += $listener.OwningProcess
        }
    }
}

foreach ($processId in $targets) {
    $process = Get-CimInstance Win32_Process -Filter "ProcessId = $processId" -ErrorAction SilentlyContinue
    if (-not $process) { continue }
    $commandLine = [string]$process.CommandLine
    if ($commandLine -match "resumeshield|uvicorn|vite|npm") {
        Write-Host "Stopping demo process PID $processId"
        Stop-Process -Id $processId -Force -ErrorAction SilentlyContinue
    }
}

Write-Host "Demo runtime state reset. Source files and environment files were not deleted."
