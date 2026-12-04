$ErrorActionPreference = "Stop"
Set-Location $PSScriptRoot
$port = 8001
$url = "http://127.0.0.1:$port/"

Write-Host ""
Write-Host "REELBOT AI - Update and Start" -ForegroundColor DarkYellow
Write-Host "--------------------------------"

if (-not (Get-Command git -ErrorAction SilentlyContinue)) {
    Write-Host "Git is not installed. Install Git for Windows, then run this launcher again." -ForegroundColor Red
    Read-Host "Press Enter to close"
    exit 1
}

Write-Host "Updating project from GitHub..."
git pull --ff-only
if ($LASTEXITCODE -ne 0) {
    Write-Host "Git update failed. Resolve the Git message before starting." -ForegroundColor Red
    Read-Host "Press Enter to close"
    exit 1
}

if (-not (Test-Path ".venv\Scripts\python.exe")) {
    Write-Host "Creating Python environment..."
    py -3 -m venv .venv
    if ($LASTEXITCODE -ne 0) {
        Write-Host "Python 3 was not found. Install Python 3.11+ with Add to PATH enabled." -ForegroundColor Red
        Read-Host "Press Enter to close"
        exit 1
    }
}

$python = Join-Path $PSScriptRoot ".venv\Scripts\python.exe"
Write-Host "Checking dependencies..."
& $python -m pip install -r requirements.txt
if ($LASTEXITCODE -ne 0) {
    Write-Host "Dependency installation failed." -ForegroundColor Red
    Read-Host "Press Enter to close"
    exit 1
}

$listener = Get-NetTCPConnection -LocalPort $port -State Listen -ErrorAction SilentlyContinue | Select-Object -First 1
if ($listener) {
    $process = Get-CimInstance Win32_Process -Filter "ProcessId=$($listener.OwningProcess)" -ErrorAction SilentlyContinue
    if ($process -and $process.CommandLine -match "uvicorn.*reelbot.api:app") {
        Write-Host "REELBOT is already running on port $port. Git update applied; reload watcher should refresh it." -ForegroundColor Green
        Start-Process $url
        exit 0
    }
    Write-Host "Port $port is occupied by another application." -ForegroundColor Red
    Read-Host "Press Enter to close"
    exit 1
}

Write-Host "Starting REELBOT on port $port..."
$command = "& '$python' -m uvicorn reelbot.api:app --reload --host 127.0.0.1 --port $port"
Start-Process powershell.exe -ArgumentList @("-NoExit","-ExecutionPolicy","Bypass","-Command",$command) -WorkingDirectory $PSScriptRoot

$ready = $false
for ($i = 0; $i -lt 30; $i++) {
    Start-Sleep -Seconds 1
    try {
        $response = Invoke-WebRequest -Uri "$($url)health" -TimeoutSec 2 -UseBasicParsing
        if ($response.StatusCode -eq 200) { $ready = $true; break }
    } catch {}
}
if ($ready) {
    Write-Host "REELBOT is ready. Opening browser..." -ForegroundColor Green
    Start-Process $url
} else {
    Write-Host "Server did not become ready in 30 seconds. Check the REELBOT server window." -ForegroundColor Red
}
