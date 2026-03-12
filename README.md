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

## Installation

```bash
# Clone the repo
git clone https://github.com/adixplayz/NSG-Network-Troubleshooter.git
cd NSG-Network-Troubleshooter

# Install
pip install .
```

## Usage

```bash
# Local diagnostics only
nsg-troubleshoot

# Test against a remote target
nsg-troubleshoot -t 10.0.0.1

# Test against a hostname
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

## Platform Support

Works on both **Linux** and **Windows**, automatically using the right commands for each platform (`ip`/`ethtool`/`ss` on Linux, `ipconfig`/`Get-NetAdapter`/`netstat` on Windows).

## Requirements

- Python 3.8+
- No third-party dependencies — uses only the Python standard library and OS network tools
