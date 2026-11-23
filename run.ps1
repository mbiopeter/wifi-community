param()

$ErrorActionPreference = "Stop"
$projectRoot = $PSScriptRoot
$frontendRoot = Join-Path $projectRoot "frontend"
$venvRoot = Join-Path $projectRoot ".venv"
$pythonPath = Join-Path $venvRoot "Scripts\python.exe"
$logRoot = Join-Path $projectRoot "logs\run"
$services = [System.Collections.Generic.List[System.Diagnostics.Process]]::new()
$startedServiceNames = [System.Collections.Generic.List[string]]::new()

function Invoke-CheckedCommand {
    param([string]$FilePath, [string[]]$Arguments, [string]$WorkingDirectory)
    Push-Location $WorkingDirectory
    try {
        & $FilePath @Arguments
        if ($LASTEXITCODE -ne 0) {
            throw "Command failed ($LASTEXITCODE): $FilePath $($Arguments -join ' ')"
        }
    } finally {
        Pop-Location
    }
}

function Get-FrontendDependencyHash {
    param([string]$PackagePath)
    $manifest = Get-Content -LiteralPath $PackagePath -Raw | ConvertFrom-Json
    $lockPath = Join-Path (Split-Path -Parent $PackagePath) "package-lock.json"
    $lockHash = if (Test-Path -LiteralPath $lockPath) { (Get-FileHash -LiteralPath $lockPath -Algorithm SHA256).Hash } else { "missing-lockfile" }
    $dependencyInfo = [ordered]@{
        dependencies = $manifest.dependencies
        devDependencies = $manifest.devDependencies
        lockHash = $lockHash
    }
    $serialized = ConvertTo-Json -InputObject $dependencyInfo -Depth 20 -Compress
    $sha = [System.Security.Cryptography.SHA256]::Create()
    try {
        $bytes = [System.Text.Encoding]::UTF8.GetBytes($serialized)
        return [BitConverter]::ToString($sha.ComputeHash($bytes)).Replace("-", "")
    } finally {
        $sha.Dispose()
    }
}

function Start-LocalService {
    param([string]$Name, [string]$FilePath, [string[]]$Arguments, [string]$WorkingDirectory)
    $process = Start-Process -FilePath $FilePath -ArgumentList $Arguments -WorkingDirectory $WorkingDirectory `
        -WindowStyle Hidden -PassThru `
        -RedirectStandardOutput (Join-Path $logRoot "$Name.out.log") `
        -RedirectStandardError (Join-Path $logRoot "$Name.err.log")
    $services.Add($process)
    $startedServiceNames.Add($Name)
    Write-Host "Started $Name (PID $($process.Id))."
}

function Get-LocalPortOwner {
    param([int]$Port)
    $listener = Get-NetTCPConnection -LocalPort $Port -State Listen -ErrorAction SilentlyContinue | Select-Object -First 1
    if (-not $listener) { return $null }
    $ownerProcess = Get-Process -Id $listener.OwningProcess -ErrorAction SilentlyContinue
    if (-not $ownerProcess) { return $null }
    $processInfo = Get-CimInstance Win32_Process -Filter "ProcessId = $($listener.OwningProcess)" -ErrorAction SilentlyContinue
    [pscustomobject]@{ Process = $ownerProcess; CommandLine = [string]$processInfo.CommandLine }
}

function Test-LocalPort {
    param([int]$Port)
    $client = [System.Net.Sockets.TcpClient]::new()
    $waitHandle = $null
    try {
        $pending = $client.BeginConnect("127.0.0.1", $Port, $null, $null)
        $waitHandle = $pending.AsyncWaitHandle
        if (-not $waitHandle.WaitOne(500)) { return $false }
        $client.EndConnect($pending)
        return $client.Connected
    } catch {
        return $false
    } finally {
        if ($waitHandle) { $waitHandle.Dispose() }
        $client.Dispose()
    }
}

function Stop-LocalServices {
    foreach ($process in $services) {
        try {
            $process.Refresh()
            if (-not $process.HasExited) {
                $null = & taskkill.exe /PID $process.Id /T /F 2>&1
                $killExitCode = $LASTEXITCODE
                $process.Refresh()
                if ($killExitCode -ne 0 -and -not $process.HasExited) {
                    try {
                        Stop-Process -Id $process.Id -Force -ErrorAction Stop
                        if (-not $process.WaitForExit(3000)) {
                            Write-Host "Process $($process.Id) did not exit after the forced stop."
                        }
                    } catch {
                        Write-Host "Could not stop process $($process.Id): $($_.Exception.Message)"
                    }
                }
            }
        } catch {
            Write-Host "Could not stop process $($process.Id): $($_.Exception.Message)"
        }
    }
}

try {
    Set-Location $projectRoot
    $systemPython = Get-Command python.exe -ErrorAction SilentlyContinue
    if (-not $systemPython) { throw "Python 3 is required. Install Python and add python.exe to PATH." }
    $node = Get-Command node.exe -ErrorAction SilentlyContinue
    if (-not $node) { throw "Node.js is required. Install Node.js 20.9 or newer and add node.exe to PATH." }
    $npm = Get-Command npm.cmd -ErrorAction SilentlyContinue
    if (-not $npm) { throw "Node.js and npm are required. Install Node.js 20.9 or newer and add npm.cmd to PATH." }
    $nodeVersionText = & $node.Source -p "process.versions.node"
    if ([version]$nodeVersionText -lt [version]"20.9.0") { throw "Node.js 20.9 or newer is required. Found $nodeVersionText." }

    if (-not (Test-Path $pythonPath)) {
        Write-Host "Creating the Python virtual environment..."
        Invoke-CheckedCommand -FilePath $systemPython.Source -Arguments @("-m", "venv", $venvRoot) -WorkingDirectory $projectRoot
    }

    $requirementsPath = Join-Path $projectRoot "requirements.txt"
    $requirementsHash = (Get-FileHash -LiteralPath $requirementsPath -Algorithm SHA256).Hash
    $pythonMarker = Join-Path $venvRoot ".requirements-hash"
    $pythonReady = $false
    & $pythonPath -c "import flask, requests, dotenv"
    $pythonReady = $LASTEXITCODE -eq 0
    if (-not $pythonReady -or -not (Test-Path $pythonMarker) -or (Get-Content -Raw $pythonMarker) -ne $requirementsHash) {
        Write-Host "Installing Python dependencies..."
        Invoke-CheckedCommand -FilePath $pythonPath -Arguments @("-m", "pip", "install", "-r", $requirementsPath) -WorkingDirectory $projectRoot
        Set-Content -LiteralPath $pythonMarker -Value $requirementsHash -NoNewline
    } else {
        Write-Host "Python dependencies are already installed."
    }

    if (-not (Test-Path (Join-Path $projectRoot ".env"))) {
        Copy-Item -LiteralPath (Join-Path $projectRoot ".env.example") -Destination (Join-Path $projectRoot ".env")
        Write-Host "Created .env from .env.example. Review the administrator password and payment settings before accepting payments."
    }

    $packagePath = Join-Path $frontendRoot "package.json"
    $packageHash = Get-FrontendDependencyHash -PackagePath $packagePath
    $nodeModules = Join-Path $frontendRoot "node_modules"
    $frontendMarker = Join-Path $nodeModules ".wifi-dependencies-hash"
    $nextCli = Join-Path $nodeModules "next\dist\bin\next"
    $reactPackage = Join-Path $nodeModules "react\package.json"
    $frontendNeedsInstall = -not (Test-Path $nodeModules) -or -not (Test-Path $frontendMarker) -or -not (Test-Path $nextCli) -or -not (Test-Path $reactPackage)
    if (-not $frontendNeedsInstall) {
        $frontendNeedsInstall = (Get-Content -Raw $frontendMarker) -ne $packageHash
    }
    if ($frontendNeedsInstall) {
        Write-Host "Installing Next.js and shadcn/ui dependencies..."
        Invoke-CheckedCommand -FilePath $npm.Source -Arguments @("install", "--no-audit", "--no-fund") -WorkingDirectory $frontendRoot
    } else {
        Write-Host "Frontend dependencies are already installed."
    }

    $requiredUiComponents = @("button", "card", "input", "label", "badge", "dialog", "separator", "skeleton", "chart")
    $missingUiComponents = @($requiredUiComponents | Where-Object { -not (Test-Path (Join-Path $frontendRoot "components\ui\$_.jsx")) })
    if ($missingUiComponents.Count -gt 0) {
        Write-Host "Adding the shared shadcn/ui components..."
        $shadcnArguments = @("exec", "--", "shadcn", "add") + $missingUiComponents + @("--yes")
        Invoke-CheckedCommand -FilePath $npm.Source -Arguments $shadcnArguments -WorkingDirectory $frontendRoot
        Invoke-CheckedCommand -FilePath $npm.Source -Arguments @("install", "--no-audit", "--no-fund") -WorkingDirectory $frontendRoot
    }
    New-Item -ItemType Directory -Force -Path $nodeModules | Out-Null
    $packageHash = Get-FrontendDependencyHash -PackagePath $packagePath
    Set-Content -LiteralPath $frontendMarker -Value $packageHash -NoNewline

    New-Item -ItemType Directory -Force -Path $logRoot | Out-Null
    $flaskPort = 5000
    if ($env:PORT -match '^\d+$') {
        $flaskPort = [int]$env:PORT
    } else {
        $portSetting = Get-Content (Join-Path $projectRoot ".env") | Where-Object { $_ -match '^\s*PORT\s*=\s*\d+' } | Select-Object -First 1
        if ($portSetting -match '^\s*PORT\s*=\s*(\d+)') { $flaskPort = [int]$Matches[1] }
    }
    if (-not $env:BACKEND_URL) { $env:BACKEND_URL = "http://127.0.0.1:$flaskPort" }

    $frontendPort = 3001
    if ($env:FRONTEND_PORT -match '^\d+$') {
        $frontendPort = [int]$env:FRONTEND_PORT
    } else {
        $frontendPortSetting = Get-Content (Join-Path $projectRoot ".env") | Where-Object { $_ -match '^\s*FRONTEND_PORT\s*=\s*\d+' } | Select-Object -First 1
        if ($frontendPortSetting -match '^\s*FRONTEND_PORT\s*=\s*(\d+)') { $frontendPort = [int]$Matches[1] }
    }

    Start-LocalService -Name "flask" -FilePath $pythonPath -Arguments @("app.py") -WorkingDirectory $projectRoot
    Start-LocalService -Name "expiry-worker" -FilePath $pythonPath -Arguments @("expiry_worker.py") -WorkingDirectory $projectRoot
    $nextReused = $false
    if (Test-LocalPort -Port $frontendPort) {
        $portOwner = Get-LocalPortOwner -Port $frontendPort
        $isProjectNext = $portOwner -and $portOwner.Process.ProcessName -eq "node" -and $portOwner.CommandLine -like "*$frontendRoot*" -and $portOwner.CommandLine -match "(?i)next.*dev"
        if ($isProjectNext) {
            $nextReused = $true
            $services.Add($portOwner.Process)
            Write-Host "Reusing the existing Wi-Fi Next.js app on port $frontendPort; it will stop with this run."
        } else {
            try {
                $existingPage = Invoke-WebRequest -Uri "http://127.0.0.1:$frontendPort/" -TimeoutSec 5 -UseBasicParsing
                if ($existingPage.Content -match "/_next/static/") {
                    for ($attempt = 0; $attempt -lt 10 -and -not $nextReused; $attempt++) {
                        try {
                            $existingHealth = Invoke-RestMethod -Uri "http://127.0.0.1:$frontendPort/health" -TimeoutSec 3
                            if ($existingHealth.network_mode -and $null -ne $existingHealth.paystack_configured) {
                                $nextReused = $true
                                Write-Host "Reusing the Wi-Fi app already listening on port $frontendPort."
                            }
                        } catch { if ($attempt -lt 9) { Start-Sleep -Seconds 1 } }
                    }
                }
            } catch { }
            if (-not $nextReused) {
                throw "Port $frontendPort is already in use by another service. Stop that service or set FRONTEND_PORT to a free port, then run this script again."
            }
        }
    } else {
        if (-not (Test-Path $nextCli)) { throw "Next.js CLI is missing at $nextCli. Run this script again to install frontend dependencies." }
        Start-LocalService -Name "next" -FilePath $node.Source -Arguments @("`"$nextCli`"", "dev", "--hostname", "0.0.0.0", "--port", "$frontendPort") -WorkingDirectory $frontendRoot
    }

    Write-Host "Waiting for Flask and Next.js to become ready..."
    $deadline = (Get-Date).AddSeconds(120)
    $backendReady = $false
    $frontendReady = $false
    while ((Get-Date) -lt $deadline -and (-not $backendReady -or -not $frontendReady)) {
        foreach ($process in $services) {
            $process.Refresh()
            if ($process.HasExited) { throw "A service stopped during startup. Check logs in $logRoot." }
        }
        if (-not $backendReady) {
            try { $null = Invoke-RestMethod -Uri "http://127.0.0.1:$flaskPort/health" -TimeoutSec 2; $backendReady = $true } catch { }
        }
        if (-not $frontendReady) {
            try { $null = Invoke-WebRequest -Uri "http://127.0.0.1:$frontendPort/" -TimeoutSec 2 -UseBasicParsing; $frontendReady = $true } catch { }
        }
        if (-not $backendReady -or -not $frontendReady) { Start-Sleep -Seconds 2 }
    }
    if (-not $backendReady -or -not $frontendReady) { throw "Startup timed out. Check logs in $logRoot." }
    foreach ($process in $services) {
        $process.Refresh()
        if ($process.HasExited) { throw "A service stopped during startup. Check logs in $logRoot." }
    }

    Write-Host ""
    Write-Host "Wi-Fi subscription app is running."
    Write-Host "Customer portal: http://localhost:$frontendPort/"
    Write-Host "Admin dashboard: http://localhost:$frontendPort/admin"
    Write-Host "Service logs: $logRoot"
    Write-Host "Press Ctrl+C to stop all services."
    while ($true) {
        Start-Sleep -Seconds 2
        if ($nextReused -and -not (Test-LocalPort -Port $frontendPort)) { throw "The previously running Next.js service stopped." }
        foreach ($process in $services) {
            $process.Refresh()
            if ($process.HasExited) { throw "A service stopped. Check logs in $logRoot." }
        }
    }
} catch {
    Write-Host "Startup failed: $($_.Exception.Message)"
    foreach ($serviceName in $startedServiceNames) {
        $errorLog = Join-Path $logRoot "$serviceName.err.log"
        $outputLog = Join-Path $logRoot "$serviceName.out.log"
        foreach ($logPath in @($errorLog, $outputLog)) {
            if (Test-Path $logPath) {
                $lines = Get-Content -LiteralPath $logPath -Tail 18 -ErrorAction SilentlyContinue
                if ($lines) {
                    Write-Host "--- $logPath ---"
                    $lines | ForEach-Object { Write-Host $_ }
                }
            }
        }
    }
    Write-Error $_
} finally {
    Stop-LocalServices
}
