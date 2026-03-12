"""Layer 2 — Data Link: MAC addresses, ARP table, switch connectivity."""

from ..utils import get_os, run_cmd, print_status, print_layer_header


def check(target=None):
    print_layer_header(2, "Data Link")
    results = {"layer": 2, "name": "Data Link", "status": "pass", "issues": []}
    os_type = get_os()

    # ── MAC address check ────────────────────────────────────────────
    _check_mac(results, os_type)

    # ── ARP table check ──────────────────────────────────────────────
    _check_arp(results, os_type, target)

    if results["status"] == "pass":
        print_status("pass", "Data Link layer checks passed.")

    return results


def _check_mac(results, os_type):
    if os_type == "windows":
        rc, out, _ = run_cmd(["getmac", "/FO", "LIST"])
    else:
        rc, out, _ = run_cmd(["ip", "link", "show"])
        if rc != 0:
            rc, out, _ = run_cmd(["ifconfig", "-a"])

    if rc != 0:
        results["status"] = "warn"
        results["issues"].append("Could not retrieve MAC addresses.")
        print_status("warn", "Could not retrieve MAC addresses.")
        return

    print_status("pass", "MAC addresses retrieved successfully.")


def _check_arp(results, os_type, target):
    if os_type == "windows":
        rc, out, _ = run_cmd(["arp", "-a"])
    else:
        rc, out, _ = run_cmd(["ip", "neigh", "show"])
        if rc != 0:
            rc, out, _ = run_cmd(["arp", "-a"])

    if rc != 0:
        results["status"] = "warn"
        results["issues"].append("Could not read ARP table.")
        print_status("warn", "Could not read ARP table.")
        return

    entries = [l for l in out.splitlines() if l.strip()]
    print_status("info", f"ARP table has {len(entries)} entries.")

    # If a target is specified, check if it appears in the ARP table
    if target:
        if target in out:
            print_status("pass", f"Target {target} found in ARP table (L2 reachable).")
        else:
            print_status("info", f"Target {target} not in ARP table (may be on a different subnet).")

    # Check for incomplete ARP entries (possible L2 issue)
    incomplete = [l for l in entries if "incomplete" in l.lower() or "FAILED" in l]
    if incomplete:
        results["status"] = "warn"
        results["issues"].append(
            f"{len(incomplete)} incomplete ARP entries found — possible L2 connectivity issues."
        )
        print_status("warn", f"{len(incomplete)} incomplete/failed ARP entries detected.")
