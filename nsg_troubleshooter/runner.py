"""Main runner — orchestrates all OSI layer checks and produces a summary report."""

import argparse
import sys
import time

from .utils import color, print_status, COLORS
from . import fixes
from .layers import (
    layer1_physical,
    layer2_datalink,
    layer3_network,
    layer4_transport,
    layer5_session,
    layer6_presentation,
    layer7_application,
)

LAYERS = [
    layer1_physical,
    layer2_datalink,
    layer3_network,
    layer4_transport,
    layer5_session,
    layer6_presentation,
    layer7_application,
]

RECOMMENDATIONS = {
    1: [
        "Check that network cables are securely connected.",
        "Verify the NIC is enabled in BIOS/OS settings.",
        "Try a different Ethernet port or cable.",
        "For Wi-Fi: ensure the adapter is enabled and in range of the AP.",
    ],
    2: [
        "Clear the ARP cache and retry: 'ip neigh flush all' (Linux) or 'arp -d *' (Windows).",
        "Verify the switch port configuration (VLAN, speed/duplex).",
        "Check for MAC address filtering on the switch or access point.",
        "Look for duplicate IP/MAC conflicts on the network.",
    ],
    3: [
        "Verify IP address configuration (static or DHCP).",
        "Check the default gateway is correct and reachable.",
        "Review routing tables: 'ip route' (Linux) or 'route print' (Windows).",
        "Ensure the subnet mask is correct.",
        "Check for IP conflicts with 'arping' or Windows IP conflict detection.",
    ],
    4: [
        "Check firewall rules — ensure required ports are open.",
        "Verify the service is listening on the expected port.",
        "For NSG/cloud firewalls: check inbound/outbound security group rules.",
        "Test with 'telnet <host> <port>' or 'Test-NetConnection -Port' (Windows).",
        "Check for NAT or port forwarding misconfigurations.",
    ],
    5: [
        "Investigate high TIME_WAIT counts — may need to tune TCP keepalive settings.",
        "High CLOSE_WAIT indicates the application is not closing sockets — check application logs.",
        "Verify session/connection limits are not exhausted.",
        "Check for proxy or load balancer session issues.",
    ],
    6: [
        "Renew or replace expired SSL/TLS certificates.",
        "Ensure the certificate chain is complete (intermediate certs included).",
        "Verify the server supports modern TLS versions (TLS 1.2+).",
        "Check for cipher suite mismatches between client and server.",
        "Validate the certificate's Common Name / SAN matches the hostname.",
    ],
    7: [
        "Check DNS configuration — try using public DNS (8.8.8.8, 1.1.1.1).",
        "Verify the application/service is running on the target host.",
        "Check application logs for errors.",
        "Test with curl/wget to rule out browser-specific issues.",
        "Verify the URL, hostname, and port are correct.",
    ],
}


FIX_MAP = {
    1: [("Reset network adapter (disable/enable)", fixes.fix_nic_reset)],
    2: [
        ("Flush ARP cache", fixes.fix_arp_flush),
        ("Reset network adapter (disable/enable)", fixes.fix_nic_reset),
    ],
    3: [
        ("Release & renew DHCP lease", fixes.fix_dhcp_renew),
        ("Reset network adapter (disable/enable)", fixes.fix_nic_reset),
    ],
}

CRITICAL_LAYERS = {1, 2, 3}


def offer_fixes(all_results, interactive):
    if not interactive:
        return

    failed_layers = [
        r["layer"] for r in all_results
        if r["status"] in ("fail", "warn") and r["layer"] in FIX_MAP
    ]
    if not failed_layers:
        return

    seen = set()
    available = []
    for layer in failed_layers:
        for label, fn in FIX_MAP[layer]:
            if id(fn) not in seen:
                seen.add(id(fn))
                available.append((label, fn, layer))

    bar = "=" * 60
    print(f"\n{color(bar, 'bold')}")
    print(f"  {color('AVAILABLE FIXES', 'bold')}")
    print(f"{color(bar, 'bold')}\n")

    for i, (label, _, layer) in enumerate(available, 1):
        print(f"    {i}. {label}  {color(f'(Layer {layer})', 'dim')}")
    print()

    choice = input(
        f"  [{color('A', 'cyan')}] Auto-fix critical  "
        f"[{color('E', 'cyan')}] Ask each  "
        f"[{color('S', 'cyan')}] Skip: "
    ).strip().lower()
    print()

    if choice in ("s", ""):
        print_status("skip", "Skipping fixes.")
        return

    auto = choice == "a"
    elevation_offered = False

    for label, fn, layer in available:
        is_critical = layer in CRITICAL_LAYERS and any(
            r["layer"] == layer and r["status"] == "fail" for r in all_results
        )

        if auto and not is_critical:
            print_status("skip", f"{label} — not critical, skipping")
            continue

        if not auto:
            answer = input(f"  Apply: {label}? [{color('y', 'cyan')}/N]: ").strip().lower()
            if answer not in ("y", "yes"):
                print_status("skip", f"Skipped {label}")
                continue

        print_status("info", f"Applying: {label}...")
        success, needs_admin, message = fn()

        if success:
            print_status("pass", message)
        elif needs_admin and not elevation_offered:
            print_status("warn", message)
            elevate = input(
                f"  Re-launch with admin privileges to apply remaining fixes? "
                f"[{color('y', 'cyan')}/N]: "
            ).strip().lower()
            if elevate in ("y", "yes"):
                fixes.relaunch_elevated()
                print_status("fail", "Could not elevate — apply fixes manually.")
                return
            elevation_offered = True
            print_status("skip", "Skipped — admin required")
        elif needs_admin:
            print_status("skip", f"Skipped {label} — admin required")
        else:
            print_status("fail", message)

    print()


def print_banner():
    banner = r"""
  _   _ ____   ____   _   _      _                      _
 | \ | / ___| / ___| | \ | | ___| |___      _____  _ __| | __
 |  \| \___ \| |  _  |  \| |/ _ \ __\ \ /\ / / _ \| '__| |/ /
 | |\  |___) | |_| | | |\  |  __/ |_ \ V  V / (_) | |  |   <
 |_| \_|____/ \____| |_| \_|\___|\__| \_/\_/ \___/|_|  |_|\_\
  _____                 _     _           _                 _
 |_   _| __ ___  _   _| |__ | | ___  ___| |__   ___   ___ | |_ ___ _ __
   | || '__/ _ \| | | | '_ \| |/ _ \/ __| '_ \ / _ \ / _ \| __/ _ \ '__|
   | || | | (_) | |_| | |_) | |  __/\__ \ | | | (_) | (_) | ||  __/ |
   |_||_|  \___/ \__,_|_.__/|_|\___||___/_| |_|\___/ \___/ \__\___|_|
"""
    print(color(banner, "cyan"))
    print(color("  OSI Layer Network Diagnostics Tool", "bold"))
    print(color("  Troubleshooting Layers 1-7\n", "dim"))


def print_summary(all_results):
    bar = "=" * 60
    print(f"\n{color(bar, 'bold')}")
    print(f"  {color('DIAGNOSTIC SUMMARY', 'bold')}")
    print(f"{color(bar, 'bold')}\n")

    has_issues = False
    for r in all_results:
        status = r["status"]
        layer_num = r["layer"]
        layer_name = r["name"]

        if status == "pass":
            icon = color("PASS", "green")
        elif status == "warn":
            icon = color("WARN", "yellow")
            has_issues = True
        elif status == "fail":
            icon = color("FAIL", "red")
            has_issues = True
        else:
            icon = color("SKIP", "dim")

        print(f"  Layer {layer_num} ({layer_name:14s})  [{icon}]")

        for issue in r.get("issues", []):
            print(f"    {color('>', 'red')} {issue}")

    # ── Recommendations ──────────────────────────────────────────────
    if has_issues:
        print(f"\n{color(bar, 'bold')}")
        print(f"  {color('RECOMMENDATIONS', 'bold')}")
        print(f"{color(bar, 'bold')}\n")

        for r in all_results:
            if r["status"] in ("warn", "fail") and r["issues"]:
                layer_num = r["layer"]
                layer_label = f"Layer {layer_num} ({r['name']})"
                print(f"  {color(layer_label, 'yellow')}:")
                for rec in RECOMMENDATIONS.get(layer_num, []):
                    print(f"    - {rec}")
                print()
    else:
        print(f"\n  {color('All layers passed! No issues detected.', 'green')}\n")


def main():
    parser = argparse.ArgumentParser(
        description="NSG Network Troubleshooter — OSI Layer Diagnostics",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""\
examples:
  nsg-troubleshoot                        # Local diagnostics only
  nsg-troubleshoot -t 10.0.0.1            # Local + remote target
  nsg-troubleshoot -t example.com         # Test against a hostname
  nsg-troubleshoot -t 192.168.1.1 -v      # Verbose output
""",
    )
    parser.add_argument(
        "-t", "--target",
        help="Target IP or hostname to test remote connectivity against.",
    )
    parser.add_argument(
        "-v", "--verbose",
        action="store_true",
        help="Show more detailed output.",
    )

    args = parser.parse_args()
    interactive = sys.stdin.isatty() and sys.stdout.isatty()

    print_banner()

    if not args.target and interactive:
        user_input = input(
            f"  Enter target IP or hostname (or press {color('Enter', 'cyan')} for local only): "
        ).strip()
        if user_input:
            args.target = user_input
        print()

    if args.target:
        print(f"  Target: {color(args.target, 'bold')}")
    else:
        print(f"  Mode:   {color('Local diagnostics only', 'bold')}")

    start_time = time.time()
    all_results = []

    for layer_module in LAYERS:
        result = layer_module.check(target=args.target)
        all_results.append(result)

    elapsed = time.time() - start_time

    print_summary(all_results)
    offer_fixes(all_results, interactive)
    print(f"  {color(f'Completed in {elapsed:.1f}s', 'dim')}\n")

    # Exit code: 2 if any FAIL, 1 if any WARN, 0 if all PASS
    statuses = [r["status"] for r in all_results]
    exit_code = 2 if "fail" in statuses else 1 if "warn" in statuses else 0

    if interactive:
        input(f"  Press {color('Enter', 'cyan')} to exit...")

    sys.exit(exit_code)


if __name__ == "__main__":
    main()
