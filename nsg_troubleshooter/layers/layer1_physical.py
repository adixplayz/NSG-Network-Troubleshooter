"""Layer 1 — Physical: NIC status, link state, cable/connection health."""

import os

from ..utils import get_os, run_cmd, has_command, print_status, print_layer_header


def _read_sysfs(iface, attr):
    """Read a sysfs attribute for a network interface, or return None."""
    path = f"/sys/class/net/{iface}/{attr}"
    try:
        with open(path) as f:
            return f.read().strip()
    except (OSError, IOError):
        return None


def check(target=None):
    print_layer_header(1, "Physical")
    results = {"layer": 1, "name": "Physical", "status": "pass", "issues": []}
    os_type = get_os()

    # ── Check network interfaces ─────────────────────────────────────
    if os_type == "windows":
        _check_windows(results)
    else:
        _check_linux(results)

    if results["status"] == "pass":
        print_status("pass", "All network interfaces look healthy.")

    return results


def _check_linux(results):
    # List interfaces and their state
    rc, out, _ = run_cmd(["ip", "link", "show"])
    if rc != 0:
        # Fallback to ifconfig
        rc, out, _ = run_cmd(["ifconfig", "-a"])
        if rc != 0:
            results["status"] = "fail"
            results["issues"].append(
                "Cannot query network interfaces (ip/ifconfig not available)."
            )
            print_status("fail", "Cannot query network interfaces.")
            return

    # Parse ip link output for interface states.
    # Note: many wired interfaces (especially under NetworkManager) report
    # "state UNKNOWN" even when fully connected — treat that as active.
    active_count = 0
    for line in out.splitlines():
        if ": " in line and "state" in line.upper():
            iface = line.split(": ")[1].split(":")[0].strip() if ": " in line else ""
            # Strip VLAN/alias suffixes like enp0s31f6@if2
            iface = iface.split("@")[0]
            if "LOOPBACK" in line:
                continue
            line_upper = line.upper()
            is_up = "STATE UP" in line_upper or "STATE UNKNOWN" in line_upper
            has_up_flag = "UP" in line.split(">")[0] if ">" in line else False
            if is_up or has_up_flag:
                active_count += 1
                # Show the actual kernel state for transparency
                if "STATE UNKNOWN" in line_upper:
                    print_status("pass", f"Interface {iface}: UP (kernel state UNKNOWN — normal for many wired drivers)")
                else:
                    print_status("pass", f"Interface {iface}: UP")

                # Check speed/duplex with ethtool if available
                if has_command("ethtool"):
                    rc2, etool_out, _ = run_cmd(["ethtool", iface])
                    if rc2 == 0:
                        for eline in etool_out.splitlines():
                            if "Speed:" in eline:
                                print_status("info", f"  {eline.strip()}")
                            if "Duplex:" in eline:
                                print_status("info", f"  {eline.strip()}")
                            if "Link detected:" in eline:
                                if "yes" not in eline.lower():
                                    results["status"] = "warn"
                                    results["issues"].append(
                                        f"{iface}: ethtool reports no link detected."
                                    )
                                    print_status("warn", f"  {eline.strip()}")
            elif "STATE DOWN" in line_upper:
                # Check /sys carrier as a second opinion — interface may
                # still have carrier even if ip-link says DOWN (rare).
                carrier = _read_sysfs(iface, "carrier")
                if carrier == "1":
                    active_count += 1
                    print_status("pass", f"Interface {iface}: DOWN per ip-link but carrier detected")
                else:
                    print_status("warn", f"Interface {iface}: DOWN")
                    results["issues"].append(f"Interface {iface} is DOWN.")

    # Fallback: if ip-link parsing found nothing, check /sys/class/net directly.
    # This catches edge cases where ip-link output format differs from expected.
    if active_count == 0:
        active_count = _check_sysfs_fallback(results)

    if active_count == 0:
        results["status"] = "fail"
        results["issues"].append(
            "No active network interfaces found. Check cables and NIC."
        )
        print_status("fail", "No active network interfaces found.")


def _check_sysfs_fallback(results):
    """Use /sys/class/net as a last-resort check for active interfaces."""
    sysnet = "/sys/class/net"
    if not os.path.isdir(sysnet):
        return 0

    count = 0
    for iface in sorted(os.listdir(sysnet)):
        if iface == "lo":
            continue
        operstate = _read_sysfs(iface, "operstate") or "unknown"
        carrier = _read_sysfs(iface, "carrier")
        if operstate in ("up", "unknown") or carrier == "1":
            count += 1
            note = f" (operstate={operstate})" if operstate != "up" else ""
            print_status("pass", f"Interface {iface}: carrier detected{note}")
    return count


def _check_windows(results):
    # Use PowerShell Get-NetAdapter
    rc, out, _ = run_cmd(
        ["powershell", "-Command", "Get-NetAdapter | Format-List Name,Status,LinkSpeed,MediaConnectionState"]
    )
    if rc != 0:
        # Fallback to ipconfig
        rc, out, _ = run_cmd(["ipconfig", "/all"])
        if rc != 0:
            results["status"] = "fail"
            results["issues"].append("Cannot query network adapters.")
            print_status("fail", "Cannot query network adapters.")
            return
        print_status("info", "Used ipconfig /all (PowerShell unavailable).")
        return

    active_count = 0
    current_adapter = ""
    for line in out.splitlines():
        line = line.strip()
        if line.startswith("Name"):
            current_adapter = line.split(":", 1)[-1].strip()
        elif line.startswith("Status"):
            status = line.split(":", 1)[-1].strip()
            if status.lower() == "up":
                active_count += 1
                print_status("pass", f"Adapter {current_adapter}: UP")
            else:
                print_status("warn", f"Adapter {current_adapter}: {status}")
                results["issues"].append(f"Adapter {current_adapter} is {status}.")
        elif line.startswith("LinkSpeed"):
            speed = line.split(":", 1)[-1].strip()
            print_status("info", f"  Link Speed: {speed}")

    if active_count == 0:
        results["status"] = "fail"
        results["issues"].append(
            "No active network adapters found. Check cables and NIC."
        )
        print_status("fail", "No active network adapters found.")
