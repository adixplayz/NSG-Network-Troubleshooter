@echo off
REM NSG Network Troubleshooter — Windows batch launcher
REM Falls through to PowerShell for Python detection and install guidance.
powershell -ExecutionPolicy Bypass -File "%~dp0nsg-troubleshoot.ps1" %*
