$ErrorActionPreference = "Stop"

$ProjectRoot = Split-Path -Parent $PSScriptRoot
Set-Location $ProjectRoot

$env:PATH = [Environment]::GetEnvironmentVariable("PATH", "User") + ";" +
    [Environment]::GetEnvironmentVariable("PATH", "Machine")
$env:HF_HUB_OFFLINE = "1"
$PythonPath = Join-Path $ProjectRoot ".venv\Scripts\python.exe"
if (Select-String -Quiet -Path .env -Pattern '^BUSINESS_DATABASE_TYPE=mysql$') {
    $dbDir = (Resolve-Path ..\support-mysql).Path
    $bin = 'C:\Program Files\MySQL\MySQL Server 8.4\bin'
    function Test-ProjectDatabase {
        & $PythonPath -c "import socket,sys; s=socket.socket(); s.settimeout(2); sys.exit(int(s.connect_ex(('127.0.0.1',13306)) != 0))"
        return $LASTEXITCODE -eq 0
    }
    if (-not (Test-ProjectDatabase)) {
        Start-Process "$bin\mysqld.exe" -ArgumentList "--defaults-file=$dbDir\my.ini" -WindowStyle Hidden
        for ($i=0; $i -lt 30; $i++) {
            Start-Sleep -Seconds 1
            if (Test-ProjectDatabase) { break }
        }
        if (-not (Test-ProjectDatabase)) { throw "Check $dbDir\server.err" }
    }
}

New-Item -ItemType Directory -Force -Path "data\logs" | Out-Null

function Test-Url([string]$Url) {
    try {
        Invoke-WebRequest -UseBasicParsing -Uri $Url -TimeoutSec 2 | Out-Null
        return $true
    }
    catch {
        return $false
    }
}

if (-not (Test-Url "http://127.0.0.1:8080/health")) {
    Write-Host "Starting the FastAPI service..." -ForegroundColor Cyan
    $Service = Start-Process -FilePath $PythonPath `
        -ArgumentList @("src/run_service.py") `
        -WorkingDirectory $ProjectRoot `
        -RedirectStandardOutput "data\logs\service.out.log" `
        -RedirectStandardError "data\logs\service.err.log" `
        -WindowStyle Hidden `
        -PassThru
    Set-Content -LiteralPath "data\logs\service.pid" -Value $Service.Id
}

$ServiceReady = $false
for ($i = 0; $i -lt 120; $i++) {
    if (Test-Url "http://127.0.0.1:8080/health") {
        $ServiceReady = $true
        break
    }
    Start-Sleep -Seconds 1
}
if (-not $ServiceReady) {
    Get-Content -LiteralPath "data\logs\service.err.log" -Tail 50
    throw "FastAPI failed to start. Send the log above to Codex."
}

if (-not (Test-Url "http://127.0.0.1:8501/_stcore/health")) {
    Write-Host "Starting the Streamlit app..." -ForegroundColor Cyan
    $App = Start-Process -FilePath $PythonPath `
        -ArgumentList @(
            "-m", "streamlit", "run", "src/streamlit_app.py",
            "--server.address", "127.0.0.1",
            "--server.port", "8501",
            "--server.headless", "true"
        ) `
        -WorkingDirectory $ProjectRoot `
        -RedirectStandardOutput "data\logs\app.out.log" `
        -RedirectStandardError "data\logs\app.err.log" `
        -WindowStyle Hidden `
        -PassThru
    Set-Content -LiteralPath "data\logs\app.pid" -Value $App.Id
}

$AppReady = $false
for ($i = 0; $i -lt 120; $i++) {
    if (Test-Url "http://127.0.0.1:8501/_stcore/health") {
        $AppReady = $true
        break
    }
    Start-Sleep -Seconds 1
}
if (-not $AppReady) {
    Get-Content -LiteralPath "data\logs\app.err.log" -Tail 50
    throw "Streamlit failed to start. Send the log above to Codex."
}

Write-Host ""
Write-Host "Demo started: http://127.0.0.1:8501" -ForegroundColor Green
Write-Host "Stop it with: .\scripts\stop_demo.cmd"
