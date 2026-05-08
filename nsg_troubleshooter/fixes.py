"""Network remediation fixes with graceful admin-privilege fallback."""

import ctypes
import os
import sys
import time

from .utils import run_cmd, get_os, has_command


def is_admin():
    if get_os() == "windows":
        try:
            return bool(ctypes.windll.shell32.IsUserAnAdmin())
        except Exception:
            return False
    return os.geteuid() == 0


def relaunch_elevated():
    if get_os() == "windows":
        try:
            params = " ".join(sys.argv)
            ctypes.windll.shell32.ShellExecuteW(
                None, "runas", sys.executable, params, None, 1,
            )
            sys.exit(0)
        except Exception:
            return False
    else:
        try:
            os.execvp("sudo", ["sudo", sys.executable] + sys.argv)
        except Exception:
            return False
    return False


def _needs_elevation(rc, stderr):
    if rc == 0:
        return False
    markers = [
        "requires elevation",
        "access is denied",
        "operation not permitted",
        "must be root",
        "permission denied",
        "requested operation requires elevation",
        "not permitted",
    ]
    lower = stderr.lower()
    return any(m in lower for m in markers)


def fix_dhcp_renew():
    if get_os() == "windows":
        rc1, out1, err1 = run_cmd(["ipconfig", "/release"], timeout=15)
        if _needs_elevation(rc1, err1):
            return False, True, "DHCP release requires admin privileges."
        rc2, out2, err2 = run_cmd(["ipconfig", "/renew"], timeout=30)
        if _needs_elevation(rc2, err2):
            return False, True, "DHCP renew requires admin privileges."
        if rc2 == 0:
            return True, False, "DHCP lease released and renewed."
        return False, False, f"DHCP renew failed: {err2 or out2}"
    else:
        if has_command("dhclient"):
            rc1, _, err1 = run_cmd(["dhclient", "-r"], timeout=15)
            if _needs_elevation(rc1, err1):
                return False, True, "DHCP release requires root privileges."
            rc2, _, err2 = run_cmd(["dhclient"], timeout=30)
            if _needs_elevation(rc2, err2):
                return False, True, "DHCP renew requires root privileges."
            if rc2 == 0:
                return True, False, "DHCP lease released and renewed (dhclient)."
            return False, False, f"dhclient failed: {err2}"
        elif has_command("nmcli"):
            rc, out, _ = run_cmd(
                ["nmcli", "-t", "-f", "NAME", "connection", "show", "--active"],
                timeout=10,
            )
            if rc != 0 or not out.strip():
                return False, False, "No active nmcli connections found."
            conn_name = out.strip().splitlines()[0]
            rc2, _, err2 = run_cmd(
                ["nmcli", "connection", "down", conn_name], timeout=10,
            )
            if _needs_elevation(rc2, err2):
                return False, True, "nmcli reconnect requires root privileges."
            time.sleep(1)
            rc3, _, err3 = run_cmd(
                ["nmcli", "connection", "up", conn_name], timeout=15,
            )
            if rc3 == 0:
                return True, False, f"Network connection '{conn_name}' cycled (nmcli)."
            return False, False, f"nmcli reconnect failed: {err3}"
        return False, False, "No DHCP client found (need dhclient or nmcli)."


def fix_nic_reset():
    if get_os() == "windows":
        rc, out, err = run_cmd(
            ["netsh", "interface", "show", "interface"], timeout=10,
        )
        if rc != 0:
            return False, False, f"Could not list adapters: {err}"
        adapters = []
        for line in out.splitlines():
            parts = line.split()
            if len(parts) >= 4 and parts[1].lower() == "connected":
                name = " ".join(parts[3:])
                adapters.append(name)
        if not adapters:
            return False, False, "No connected adapters found to reset."
        for name in adapters:
            rc1, _, err1 = run_cmd(
                ["netsh", "interface", "set", "interface",
                 f"name={name}", "admin=disabled"],
                timeout=10,
            )
            if _needs_elevation(rc1, err1):
                return False, True, "NIC reset requires admin privileges."
            time.sleep(2)
            run_cmd(
                ["netsh", "interface", "set", "interface",
                 f"name={name}", "admin=enabled"],
                timeout=10,
            )
        return True, False, f"Reset {len(adapters)} adapter(s): {', '.join(adapters)}"
    else:
        rc, out, _ = run_cmd(["ip", "-o", "link", "show", "up"], timeout=5)
        if rc != 0:
            return False, False, "Could not list network interfaces."
        ifaces = []
        for line in out.splitlines():
            parts = line.split(":")
            if len(parts) >= 2:
                name = parts[1].strip().split("@")[0]
                if name != "lo":
                    ifaces.append(name)
        if not ifaces:
            return False, False, "No active interfaces found to reset."
        for iface in ifaces:
            rc1, _, err1 = run_cmd(["ip", "link", "set", iface, "down"], timeout=5)
            if _needs_elevation(rc1, err1):
                return False, True, "NIC reset requires root privileges."
            time.sleep(1)
            run_cmd(["ip", "link", "set", iface, "up"], timeout=5)
        return True, False, f"Reset {len(ifaces)} interface(s): {', '.join(ifaces)}"


def fix_arp_flush():
    if get_os() == "windows":
        rc, out, err = run_cmd(
            ["netsh", "interface", "ip", "delete", "arpcache"], timeout=10,
        )
        if _needs_elevation(rc, err):
            return False, True, "ARP flush requires admin privileges."
        if rc == 0:
            return True, False, "ARP cache flushed."
        rc2, out2, err2 = run_cmd(["arp", "-d", "*"], timeout=10)
        if _needs_elevation(rc2, err2):
            return False, True, "ARP flush requires admin privileges."
        if rc2 == 0:
            return True, False, "ARP cache flushed (arp -d)."
        return False, False, f"ARP flush failed: {err or err2}"
    else:
        rc, out, err = run_cmd(
            ["ip", "-s", "-s", "neigh", "flush", "all"], timeout=10,
        )
        if _needs_elevation(rc, err):
            return False, True, "ARP flush requires root privileges."
        if rc == 0:
            return True, False, "ARP/neighbor cache flushed."
        return False, False, f"ARP flush failed: {err}"
