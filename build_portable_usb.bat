@echo off
REM ============================================================
REM  Build a portable USB folder with embedded Python runtime.
REM  No Python or PyInstaller needed on the target machine.
REM  Run this on YOUR machine to prepare the USB contents.
REM ============================================================

setlocal enabledelayedexpansion

set "PYTHON_VERSION=3.12.8"
set "PYTHON_ZIP=python-3.12.8-embed-amd64.zip"
set "PYTHON_URL=https://www.python.org/ftp/python/%PYTHON_VERSION%/%PYTHON_ZIP%"
set "OUT_DIR=portable_usb"

echo.
echo  NSG Network Troubleshooter — Portable USB Builder
echo  ===================================================
echo.

REM --- Clean previous build ---
if exist "%OUT_DIR%" (
    echo  [*] Removing previous portable build...
    rmdir /s /q "%OUT_DIR%"
)

mkdir "%OUT_DIR%"
mkdir "%OUT_DIR%\python"
mkdir "%OUT_DIR%\nsg_troubleshooter"
mkdir "%OUT_DIR%\nsg_troubleshooter\layers"

REM --- Download embeddable Python ---
echo  [*] Downloading Python %PYTHON_VERSION% embeddable package...
powershell -Command "Invoke-WebRequest -Uri '%PYTHON_URL%' -OutFile '%PYTHON_ZIP%'"
if errorlevel 1 (
    echo  [ERROR] Failed to download Python. Check your internet connection.
    exit /b 1
)

echo  [*] Extracting Python runtime...
powershell -Command "Expand-Archive -Path '%PYTHON_ZIP%' -DestinationPath '%OUT_DIR%\python' -Force"
del "%PYTHON_ZIP%"

REM --- Copy application code ---
echo  [*] Copying application files...
copy /y "nsg_troubleshooter\*.py" "%OUT_DIR%\nsg_troubleshooter\" >nul
copy /y "nsg_troubleshooter\layers\*.py" "%OUT_DIR%\nsg_troubleshooter\layers\" >nul

REM --- Create the launcher ---
echo  [*] Creating USB launcher...
(
echo @echo off
echo REM NSG Network Troubleshooter — Portable USB Launcher
echo REM Just double-click this file or run it from CMD/PowerShell.
echo.
echo setlocal
echo set "SCRIPT_DIR=%%~dp0"
echo set "PYTHON=%%SCRIPT_DIR%%python\python.exe"
echo.
echo if not exist "%%PYTHON%%" ^(
echo     echo [ERROR] Embedded Python not found at %%PYTHON%%
echo     echo         Ensure the python\ folder is next to this script.
echo     pause
echo     exit /b 1
echo ^)
echo.
echo "%%PYTHON%%" -m nsg_troubleshooter %%*
echo.
echo if "%%1"=="" pause
) > "%OUT_DIR%\nsg-troubleshoot.bat"

echo.
echo  ============================================================
echo   PORTABLE BUILD SUCCESSFUL!
echo  ============================================================
echo.
echo   Output folder: %OUT_DIR%\
echo.
echo   Contents:
echo     %OUT_DIR%\nsg-troubleshoot.bat       Launcher (double-click)
echo     %OUT_DIR%\python\                     Embedded Python runtime
echo     %OUT_DIR%\nsg_troubleshooter\         Application code
echo.
echo   Copy the entire '%OUT_DIR%' folder to your USB stick.
echo   On any Windows 11 PC, double-click nsg-troubleshoot.bat
echo   or run from CMD:
echo.
echo     E:\nsg-troubleshoot.bat
echo     E:\nsg-troubleshoot.bat -t 10.0.0.1
echo.
echo   (Replace E: with your USB drive letter)
echo  ============================================================
echo.
