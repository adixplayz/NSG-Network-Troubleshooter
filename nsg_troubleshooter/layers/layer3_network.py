"""Layer 3 — Network: IP configuration, ping, routing, traceroute."""

import re
from ..utils import get_os, run_cmd, has_command, print_status, print_layer_header


def check(target=None):
    print_layer_header(3, "Network")
    results = {"layer": 3, "name": "Network", "status": "pass", "issues": []}
    os_type = get_os()

    # ── IP configuration ─────────────────────────────────────────────
    _check_ip_config(results, os_type)

    # ── Default gateway ──────────────────────────────────────────────
    gateway = _check_gateway(results, os_type)

    # ── Ping gateway ─────────────────────────────────────────────────
    if gateway:
        _ping_host(results, os_type, gateway, label="default gateway")

    # ── Ping target ──────────────────────────────────────────────────
    if target:
        _ping_host(results, os_type, target, label=f"target ({target})")

        # ── Traceroute ───────────────────────────────────────────────
        _traceroute(results, os_type, target)

    if results["status"] == "pass":
        print_status("pass", "Network layer checks passed.")

    return results


def _check_ip_config(results, os_type):
    if os_type == "windows":
        rc, out, _ = run_cmd(["ipconfig"])
    else:
        rc, out, _ = run_cmd(["ip", "addr", "show"])
        if rc != 0:
            rc, out, _ = run_cmd(["ifconfig"])

    if rc != 0:
        results["status"] = "fail"
        results["issues"].append("Cannot retrieve IP configuration.")
        print_status("fail", "Cannot retrieve IP configuration.")
        return

    # Check for a valid non-loopback IPv4 address
    ipv4_pattern = re.compile(r"inet\s+(\d+\.\d+\.\d+\.\d+)")
    if os_type == "windows":
        ipv4_pattern = re.compile(r"IPv4 Address.*?:\s*(\d+\.\d+\.\d+\.\d+)")

    addresses = ipv4_pattern.findall(out)
    real_addrs = [a for a in addresses if not a.startswith("127.")]

    if real_addrs:
        for addr in real_addrs:
            print_status("pass", f"IPv4 address: {addr}")
    else:
        results["status"] = "fail"
        results["issues"].append(
            "No valid IPv4 address assigned. Check DHCP or static IP config."
        )
        print_status("fail", "No valid IPv4 address found.")


def _check_gateway(results, os_type):
    if os_type == "windows":
        rc, out, _ = run_cmd(["powershell", "-Command",
                              "(Get-NetRoute -DestinationPrefix '0.0.0.0/0' | Select-Object -First 1).NextHop"])
        if rc != 0:
            rc, out, _ = run_cmd(["ipconfig"])
            if rc == 0:
                match = re.search(r"Default Gateway.*?:\s*(\d+\.\d+\.\d+\.\d+)", out)
                if match:
                    out = match.group(1)
                else:
                    out = ""
    else:
        rc, out, _ = run_cmd(["ip", "route", "show", "default"])
        if rc == 0 and out:
            match = re.search(r"via\s+(\S+)", out)
            out = match.group(1) if match else ""
        else:
            rc, out, _ = run_cmd(["route", "-n"])
            if rc == 0:
                for line in out.splitlines():
                    parts = line.split()
                    if parts and parts[0] == "0.0.0.0":
                        out = parts[1]
                        break

    gateway = out.strip()
    if gateway and re.match(r"\d+\.\d+\.\d+\.\d+", gateway):
        print_status("pass", f"Default gateway: {gateway}")
        return gateway
    else:
        results["status"] = "fail"
        results["issues"].append(
            "No default gateway found. Check network configuration."
        )
        print_status("fail", "No default gateway configured.")
        return None


def _ping_host(results, os_type, host, label="host"):
    count_flag = "-n" if os_type == "windows" else "-c"
    rc, out, _ = run_cmd(["ping", count_flag, "4", host], timeout=15)

    if rc == 0:
        # Extract packet loss
        loss_match = re.search(r"(\d+)%\s*(packet\s*)?loss", out, re.IGNORECASE)
        loss = loss_match.group(1) if loss_match else "0"
        if int(loss) == 0:
            print_status("pass", f"Ping {label}: 0% loss")
        elif int(loss) < 100:
            results["status"] = "warn"
            results["issues"].append(f"Ping to {label} has {loss}% packet loss.")
            print_status("warn", f"Ping {label}: {loss}% loss")
        else:
            results["status"] = "fail"
            results["issues"].append(f"Ping to {label} failed (100% loss).")
            print_status("fail", f"Ping {label}: 100% loss")
    else:
        results["status"] = "fail"
        results["issues"].append(f"Ping to {label} failed.")
        print_status("fail", f"Ping {label}: unreachable")


def _traceroute(results, os_type, target):
    if os_type == "windows":
        cmd = ["tracert", "-d", "-w", "2000", "-h", "15", target]
    else:
        if has_command("traceroute"):
            cmd = ["traceroute", "-n", "-m", "15", "-w", "2", target]
        elif has_command("tracepath"):
            cmd = ["tracepath", "-n", "-m", "15", target]
        else:
            print_status("skip", "traceroute/tracepath not installed — skipping.")
            return

    print_status("info", f"Running traceroute to {target} (max 15 hops)...")
    rc, out, _ = run_cmd(cmd, timeout=60)

    if rc == 0 and out:
        hops = [l for l in out.splitlines() if l.strip() and not l.strip().startswith("traceroute")]
        timeouts = sum(1 for h in hops if "* * *" in h or "Request timed out" in h)
        print_status("info", f"Traceroute completed: {len(hops)} hops, {timeouts} timed out.")
        if timeouts > len(hops) // 2:
            results["issues"].append(
                f"Traceroute to {target}: many hops timed out — possible firewall or routing issue."
            )
            if results["status"] == "pass":
                results["status"] = "warn"
            print_status("warn", "Many hops timed out — possible filtering or routing issue.")
    else:
        print_status("skip", "Traceroute did not complete.")
