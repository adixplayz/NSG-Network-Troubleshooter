# NSG Network Troubleshooter

An OSI Layer-by-layer network diagnostics CLI tool. Automatically tests each layer (1-7) of the OSI model, identifies where issues exist, and provides actionable recommendations.

## What It Checks

| Layer | Name         | Checks Performed |
|-------|--------------|-------------------|
| 1     | Physical     | NIC status, link state, speed/duplex |
| 2     | Data Link    | MAC addresses, ARP table, incomplete entries |
| 3     | Network      | IP config, default gateway, ping, traceroute |
| 4     | Transport    | TCP port connectivity, listening ports, firewall rules |
| 5     | Session      | Active connections, TIME_WAIT/CLOSE_WAIT analysis |
| 6     | Presentation | SSL/TLS handshake, certificate validation & expiry |
| 7     | Application  | DNS resolution, HTTP/HTTPS connectivity |

## Quick Start (No Python Knowledge Required)

Clone the repo and run the launcher script — it checks for Python automatically and tells you how to install it if missing.

**Linux / macOS:**
```bash
git clone https://github.com/adixplayz/NSG-Network-Troubleshooter.git
cd NSG-Network-Troubleshooter
chmod +x nsg-troubleshoot.sh
./nsg-troubleshoot.sh
./nsg-troubleshoot.sh -t 10.0.0.1
```

**Windows (Command Prompt or PowerShell):**
```powershell
git clone https://github.com/adixplayz/NSG-Network-Troubleshooter.git
cd NSG-Network-Troubleshooter
.\nsg-troubleshoot.bat
.\nsg-troubleshoot.bat -t 10.0.0.1
```

If Python is not installed, the script will detect your OS and print the exact install command you need (e.g. `sudo apt install python3`, `winget install Python.Python.3.12`, etc.).

## Installation (If Python Is Already Installed)

```bash
pip install .
```

Then run from anywhere:

```bash
nsg-troubleshoot
nsg-troubleshoot -t 10.0.0.1
nsg-troubleshoot -t example.com
```

Or run directly without installing:

```bash
python -m nsg_troubleshooter
python -m nsg_troubleshooter -t 8.8.8.8
```

## Output

The tool produces a color-coded report:
- **[PASS]** — Check passed, no issues
- **[WARN]** — Potential issue detected
- **[FAIL]** — Definite problem found
- **[INFO]** — Informational data
- **[SKIP]** — Check skipped (tool not available or not applicable)

At the end, a summary shows which layers have issues and provides specific recommendations for fixing them.

## Exit Codes

| Code | Meaning |
|------|---------|
| 0    | All checks passed |
| 1    | Warnings detected |
| 2    | Failures detected |

## Portable USB Deployment (No Install on Target PC)

Need to run this on a customer's Windows 11 machine that doesn't have Python? Two options:

### Option A: Single `.exe` (PyInstaller)

On **your** dev machine (one-time build):

```powershell
.\build_exe.bat
```

This produces `dist\nsg-troubleshoot.exe`. Copy it to a USB stick. On any Windows 11 PC:

```
E:\nsg-troubleshoot.exe
E:\nsg-troubleshoot.exe -t 10.0.0.1
```

### Option B: Portable folder with embedded Python

On **your** dev machine (one-time setup):

```powershell
.\build_portable_usb.bat
```

This downloads a minimal embedded Python runtime and packages everything into a `portable_usb\` folder. Copy that entire folder to USB. On any Windows 11 PC, double-click `nsg-troubleshoot.bat` or run:

```
E:\nsg-troubleshoot.bat
E:\nsg-troubleshoot.bat -t 10.0.0.1
```

| | Option A (exe) | Option B (portable) |
|---|---|---|
| Size | ~10-15 MB | ~20-25 MB |
| Files on USB | 1 file | Folder |
| Build requirement | PyInstaller | Internet (downloads Python) |
| Update code | Rebuild exe | Just copy .py files |

## Platform Support

Works on both **Linux** and **Windows**, automatically using the right commands for each platform (`ip`/`ethtool`/`ss` on Linux, `ipconfig`/`Get-NetAdapter`/`netstat` on Windows).

## Requirements

- Python 3.8+
- No third-party dependencies — uses only the Python standard library and OS network tools
