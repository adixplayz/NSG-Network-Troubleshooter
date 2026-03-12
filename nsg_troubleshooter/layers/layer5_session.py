"""Layer 5 — Session: Active connections, session state, socket statistics."""

from ..utils import get_os, run_cmd, print_status, print_layer_header


def check(target=None):
    print_layer_header(5, "Session")
    results = {"layer": 5, "name": "Session", "status": "pass", "issues": []}
    os_type = get_os()

    # ── Active connections ───────────────────────────────────────────
    _check_active_connections(results, os_type, target)

    # ── Socket statistics ────────────────────────────────────────────
    _check_socket_stats(results, os_type)

    if results["status"] == "pass":
        print_status("pass", "Session layer checks passed.")

    return results


def _check_active_connections(results, os_type, target):
    if os_type == "windows":
        rc, out, _ = run_cmd(["netstat", "-an"])
    else:
        rc, out, _ = run_cmd(["ss", "-tun"])
        if rc != 0:
            rc, out, _ = run_cmd(["netstat", "-tun"])

    if rc != 0:
        print_status("skip", "Cannot list active connections.")
        return

    lines = out.splitlines()
    established = [l for l in lines if "ESTAB" in l.upper()]
    time_wait = [l for l in lines if "TIME_WAIT" in l.upper() or "TIME-WAIT" in l.upper()]
    close_wait = [l for l in lines if "CLOSE_WAIT" in l.upper() or "CLOSE-WAIT" in l.upper()]

    print_status("info", f"Established connections: {len(established)}")

    if len(time_wait) > 100:
        results["status"] = "warn"
        results["issues"].append(
            f"High TIME_WAIT count ({len(time_wait)}) — possible connection exhaustion."
        )
        print_status("warn", f"TIME_WAIT connections: {len(time_wait)} (high)")
    elif time_wait:
        print_status("info", f"TIME_WAIT connections: {len(time_wait)}")

    if len(close_wait) > 20:
        results["status"] = "warn"
        results["issues"].append(
            f"High CLOSE_WAIT count ({len(close_wait)}) — application may not be closing sockets properly."
        )
        print_status("warn", f"CLOSE_WAIT connections: {len(close_wait)} (high)")
    elif close_wait:
        print_status("info", f"CLOSE_WAIT connections: {len(close_wait)}")

    # Check for sessions to target
    if target:
        target_sessions = [l for l in established if target in l]
        if target_sessions:
            print_status("pass", f"Active sessions to {target}: {len(target_sessions)}")
        else:
            print_status("info", f"No active sessions to {target} currently.")


def _check_socket_stats(results, os_type):
    if os_type != "windows":
        rc, out, _ = run_cmd(["ss", "-s"])
        if rc == 0:
            for line in out.splitlines():
                line = line.strip()
                if line.startswith("TCP:") or line.startswith("UDP:"):
                    print_status("info", f"  {line}")
