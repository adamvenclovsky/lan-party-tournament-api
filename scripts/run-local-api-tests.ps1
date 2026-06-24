$ErrorActionPreference = "Stop"

$projectRoot = Split-Path -Parent $PSScriptRoot
$python = Join-Path $projectRoot ".venv\Scripts\python.exe"
$tempConfig = Join-Path ([System.IO.Path]::GetTempPath()) (
    "lan-party-tavern-{0}.yaml" -f [guid]::NewGuid()
)
$launcher = $null
$serverProcessId = $null
$testExitCode = 1

if (-not (Test-Path -LiteralPath $python)) {
    throw "Virtual environment Python not found: $python"
}

$portCheck = [System.Net.Sockets.TcpClient]::new()
try {
    $connection = $portCheck.ConnectAsync("127.0.0.1", 8001)
    if ($connection.Wait(500) -and $portCheck.Connected) {
        throw "Port 8001 is already in use. Stop that process or choose another local port."
    }
}
finally {
    $portCheck.Dispose()
}

@"
---
name: Local LAN Party Tournament API test configuration
variables:
  base_url: http://127.0.0.1:8001
"@ | Set-Content -LiteralPath $tempConfig -Encoding utf8

Push-Location $projectRoot
try {
    $env:PYTHONPATH = "src"
    $launcher = Start-Process `
        -FilePath $python `
        -ArgumentList @(
            "-m", "uvicorn", "app.main:app",
            "--host", "127.0.0.1",
            "--port", "8001"
        ) `
        -WindowStyle Hidden `
        -PassThru

    $healthy = $false
    for ($attempt = 1; $attempt -le 30; $attempt++) {
        $listener = netstat -ano -p tcp |
            Select-String "^\s*TCP\s+127\.0\.0\.1:8001\s+\S+\s+LISTENING\s+(\d+)\s*$" |
            Select-Object -First 1
        if ($null -ne $listener) {
            $serverProcessId = [int]$listener.Matches[0].Groups[1].Value
        }

        try {
            $response = Invoke-WebRequest `
                -Uri "http://127.0.0.1:8001/health" `
                -TimeoutSec 1 `
                -UseBasicParsing
            if ($response.StatusCode -eq 200) {
                $healthy = $true
                break
            }
        }
        catch {
            Start-Sleep -Milliseconds 500
        }
    }

    if (-not $healthy) {
        throw "API did not become healthy on port 8001."
    }

    if ($null -eq $serverProcessId) {
        throw "Could not identify the Uvicorn process listening on port 8001."
    }

    & $python -m pytest `
        tests\test_health.tavern.yaml `
        tests\test_tournament_flow.tavern.yaml `
        tests\test_errors.tavern.yaml `
        --tavern-global-cfg $tempConfig
    $testExitCode = $LASTEXITCODE
}
finally {
    if ($null -ne $serverProcessId) {
        Stop-Process -Id $serverProcessId -ErrorAction SilentlyContinue
    }

    if ($null -ne $launcher -and -not $launcher.HasExited) {
        Stop-Process -Id $launcher.Id -ErrorAction SilentlyContinue
    }

    if (Test-Path -LiteralPath $tempConfig) {
        Remove-Item -LiteralPath $tempConfig -Force
    }

    Pop-Location
}

exit $testExitCode
