# NSG Network Troubleshooter — Windows PowerShell launcher
# Checks for Python 3 and runs the tool, or guides installation.

$ErrorActionPreference = "Stop"
$MinMajor = 3
$MinMinor = 8

function Find-Python {
    foreach ($cmd in @("python", "python3", "py")) {
        try {
            $version = & $cmd -c "import sys; print(f'{sys.version_info.major}.{sys.version_info.minor}')" 2>$null
            if ($version) {
                $parts = $version.Split(".")
                $major = [int]$parts[0]
                $minor = [int]$parts[1]
                if ($major -ge $MinMajor -and $minor -ge $MinMinor) {
                    return $cmd
                }
            }
        } catch {
            continue
        }
    }
    return $null
}

function Show-InstallInstructions {
    Write-Host ""
    Write-Host "============================================" -ForegroundColor Red
    Write-Host "  Python 3.8+ is required but not installed" -ForegroundColor Red
    Write-Host "============================================" -ForegroundColor Red
    Write-Host ""
    Write-Host "Option 1 — Microsoft Store:" -ForegroundColor Yellow
    Write-Host "  Open the Microsoft Store and search for 'Python 3'"
    Write-Host ""
    Write-Host "Option 2 — winget (recommended):" -ForegroundColor Yellow
    Write-Host "  winget install Python.Python.3.12"
    Write-Host ""
    Write-Host "Option 3 — Download installer:" -ForegroundColor Yellow
    Write-Host "  https://www.python.org/downloads/"
    Write-Host "  IMPORTANT: Check 'Add Python to PATH' during installation"
    Write-Host ""
    Write-Host "After installing, close and reopen this terminal, then try again."
    Write-Host ""
}

$pythonCmd = Find-Python

if (-not $pythonCmd) {
    Show-InstallInstructions
    exit 1
}

$scriptDir = Split-Path -Parent $MyInvocation.MyCommand.Path
& $pythonCmd -m nsg_troubleshooter @args
