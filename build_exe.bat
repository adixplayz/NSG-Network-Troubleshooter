@echo off
REM ============================================================
REM  Build a standalone nsg-troubleshoot.exe using PyInstaller
REM  Run this on YOUR machine (not the customer's).
REM  The output exe can be copied to a USB stick.
REM ============================================================

echo.
echo  NSG Network Troubleshooter — EXE Builder
echo  ==========================================
echo.

REM --- Check for Python ---
python --version >nul 2>&1
if errorlevel 1 (
    echo  [ERROR] Python is not installed or not on PATH.
    echo          Install Python 3.8+ first: winget install Python.Python.3.12
    exit /b 1
)

REM --- Install PyInstaller if missing ---
pip show pyinstaller >nul 2>&1
if errorlevel 1 (
    echo  [*] Installing PyInstaller...
    pip install pyinstaller
    if errorlevel 1 (
        echo  [ERROR] Failed to install PyInstaller.
        exit /b 1
    )
)

echo  [*] Building standalone exe...
echo.

pyinstaller ^
    --onefile ^
    --name nsg-troubleshoot ^
    --console ^
    --clean ^
    --noconfirm ^
    nsg_troubleshooter\__main__.py

if errorlevel 1 (
    echo.
    echo  [ERROR] Build failed. Check the output above.
    exit /b 1
)

echo.
echo  ============================================================
echo   BUILD SUCCESSFUL!
echo  ============================================================
echo.
echo   Output: dist\nsg-troubleshoot.exe
echo.
echo   Copy dist\nsg-troubleshoot.exe to your USB stick.
echo   On any Windows 11 PC, open CMD/PowerShell and run:
echo.
echo     E:\nsg-troubleshoot.exe
echo     E:\nsg-troubleshoot.exe -t 10.0.0.1
echo.
echo   (Replace E: with your USB drive letter)
echo  ============================================================
echo.
