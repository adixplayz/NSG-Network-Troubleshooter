"""Layer 4 — Transport: TCP/UDP port connectivity, firewall, listening ports."""

import socket
from ..utils import get_os, run_cmd, print_status, print_layer_header

# Common ports to test against a remote target
DEFAULT_PORTS = [
    (80, "HTTP"),
    (443, "HTTPS"),
    (53, "DNS"),
    (22, "SSH"),
]


def check(target=None):
    print_layer_header(4, "Transport")
    results = {"layer": 4, "name": "Transport", "status": "pass", "issues": []}
    os_type = get_os()

    # ── Local listening ports ────────────────────────────────────────
    _check_listening_ports(results, os_type)

    # ── TCP connectivity to target ───────────────────────────────────
    if target:
        _check_tcp_ports(results, target)

    # ── Firewall status ──────────────────────────────────────────────
    _check_firewall(results, os_type)

    if results["status"] == "pass":
        print_status("pass", "Transport layer checks passed.")

    return results


def _check_listening_ports(results, os_type):
    if os_type == "windows":
        rc, out, _ = run_cmd(["netstat", "-an"])
    else:
        rc, out, _ = run_cmd(["ss", "-tuln"])
        if rc != 0:
            rc, out, _ = run_cmd(["netstat", "-tuln"])

    if rc != 0:
        print_status("skip", "Cannot list listening ports (ss/netstat unavailable).")
        return

    listening = [l for l in out.splitlines() if "LISTEN" in l.upper() or "UNCONN" in l.upper()]
    print_status("info", f"{len(listening)} listening TCP/UDP ports found on this machine.")


def _check_tcp_ports(results, target):
    print_status("info", f"Testing TCP connectivity to {target}...")
    reachable = 0
    tested = 0

    for port, name in DEFAULT_PORTS:
        tested += 1
        try:
            sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            sock.settimeout(5)
            result = sock.connect_ex((target, port))
            sock.close()
            if result == 0:
                reachable += 1
                print_status("pass", f"  TCP {port} ({name}): open")
            else:
                print_status("info", f"  TCP {port} ({name}): closed/filtered")
        except socket.gaierror:
            results["status"] = "fail"
            results["issues"].append(
                f"Cannot resolve {target} — DNS issue (see Layer 7)."
            )
            print_status("fail", f"  Cannot resolve {target}")
            return
        except OSError as e:
            print_status("info", f"  TCP {port} ({name}): {e}")

    if reachable == 0 and tested > 0:
        results["status"] = "warn"
        results["issues"].append(
            f"No common TCP ports reachable on {target}. "
            "Possible firewall blocking or host is down."
        )
        print_status("warn", f"No common ports reachable on {target}.")


def _check_firewall(results, os_type):
    if os_type == "windows":
        rc, out, _ = run_cmd(
            ["powershell", "-Command", "Get-NetFirewallProfile | Select-Object Name,Enabled | Format-List"]
        )
        if rc == 0:
            print_status("info", "Windows Firewall profiles queried.")
            for line in out.splitlines():
                line = line.strip()
                if line.startswith("Name") or line.startswith("Enabled"):
                    print_status("info", f"  {line}")
        else:
            rc2, out2, _ = run_cmd(["netsh", "advfirewall", "show", "allprofiles", "state"])
            if rc2 == 0:
                for line in out2.splitlines():
                    line = line.strip()
                    if line:
                        print_status("info", f"  {line}")
            else:
                print_status("skip", "Cannot query firewall status.")
    else:
        # Check iptables
        rc, out, _ = run_cmd(["iptables", "-L", "-n", "--line-numbers"])
        if rc == 0:
            drop_rules = [l for l in out.splitlines() if "DROP" in l or "REJECT" in l]
            print_status("info", f"iptables: {len(drop_rules)} DROP/REJECT rules found.")
            if drop_rules:
                for rule in drop_rules[:5]:
                    print_status("info", f"  {rule.strip()}")
        else:
            # Try nftables
            rc, out, _ = run_cmd(["nft", "list", "ruleset"])
            if rc == 0:
                print_status("info", "nftables ruleset loaded.")
            else:
                print_status("skip", "Cannot query firewall (need root or iptables/nft unavailable).")
