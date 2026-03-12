"""Shared utilities for running system commands and formatting output."""

import platform
import subprocess
import shutil


def get_os():
    """Return 'windows' or 'linux' (treats macOS as linux-like)."""
    system = platform.system().lower()
    if system == "windows":
        return "windows"
    return "linux"


def run_cmd(cmd, timeout=30):
    """Run a shell command and return (returncode, stdout, stderr)."""
    try:
        result = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            timeout=timeout,
            shell=isinstance(cmd, str),
        )
        return result.returncode, result.stdout.strip(), result.stderr.strip()
    except subprocess.TimeoutExpired:
        return -1, "", "Command timed out"
    except FileNotFoundError:
        return -1, "", f"Command not found: {cmd[0] if isinstance(cmd, list) else cmd}"


def has_command(name):
    """Check if a command-line tool is available on PATH."""
    return shutil.which(name) is not None


# ── Pretty printing ──────────────────────────────────────────────────────

COLORS = {
    "reset": "\033[0m",
    "bold": "\033[1m",
    "red": "\033[91m",
    "green": "\033[92m",
    "yellow": "\033[93m",
    "blue": "\033[94m",
    "cyan": "\033[96m",
    "dim": "\033[2m",
}


def color(text, name):
    return f"{COLORS.get(name, '')}{text}{COLORS['reset']}"


STATUS_ICONS = {
    "pass": color("[PASS]", "green"),
    "warn": color("[WARN]", "yellow"),
    "fail": color("[FAIL]", "red"),
    "info": color("[INFO]", "cyan"),
    "skip": color("[SKIP]", "dim"),
}


def print_status(status, message):
    icon = STATUS_ICONS.get(status, "")
    print(f"  {icon} {message}")


def print_layer_header(number, name):
    bar = "=" * 60
    print(f"\n{color(bar, 'blue')}")
    print(f"  {color(f'Layer {number}', 'bold')} — {color(name, 'cyan')}")
    print(f"{color(bar, 'blue')}")
