"""Layer 7 — Application: DNS resolution, HTTP connectivity, application services."""

import socket
import urllib.request
import urllib.error
from ..utils import get_os, run_cmd, has_command, print_status, print_layer_header

# Public DNS servers to test resolution
PUBLIC_DNS = [
    ("8.8.8.8", "Google DNS"),
    ("1.1.1.1", "Cloudflare DNS"),
]


def check(target=None):
    print_layer_header(7, "Application")
    results = {"layer": 7, "name": "Application", "status": "pass", "issues": []}
    os_type = get_os()

    # ── DNS resolution ───────────────────────────────────────────────
    _check_dns(results, os_type, target)

    # ── HTTP/HTTPS connectivity ──────────────────────────────────────
    if target:
        _check_http(results, target)

    if results["status"] == "pass":
        print_status("pass", "Application layer checks passed.")

    return results


def _check_dns(results, os_type, target):
    # Test general DNS resolution
    test_domains = ["google.com", "microsoft.com"]

    for domain in test_domains:
        try:
            addr = socket.gethostbyname(domain)
            print_status("pass", f"DNS resolve {domain} -> {addr}")
        except socket.gaierror:
            results["status"] = "fail"
            results["issues"].append(f"Cannot resolve {domain} — DNS is broken.")
            print_status("fail", f"DNS resolve {domain}: FAILED")

    # Resolve the target if it's a hostname
    if target:
        try:
            addr = socket.gethostbyname(target)
            print_status("pass", f"DNS resolve {target} -> {addr}")
        except socket.gaierror:
            results["status"] = "fail"
            results["issues"].append(
                f"Cannot resolve target {target}. Check DNS configuration."
            )
            print_status("fail", f"DNS resolve {target}: FAILED")

    # Check configured DNS servers
    if os_type == "windows":
        rc, out, _ = run_cmd(
            ["powershell", "-Command", "Get-DnsClientServerAddress | Format-List InterfaceAlias,ServerAddresses"]
        )
        if rc == 0 and out:
            print_status("info", "DNS servers configured:")
            for line in out.splitlines():
                line = line.strip()
                if line:
                    print_status("info", f"  {line}")
    else:
        rc, out, _ = run_cmd(["cat", "/etc/resolv.conf"])
        if rc == 0:
            nameservers = [l for l in out.splitlines() if l.strip().startswith("nameserver")]
            if nameservers:
                print_status("info", f"DNS servers: {', '.join(l.split()[-1] for l in nameservers)}")
            else:
                results["issues"].append("No nameservers configured in /etc/resolv.conf.")
                print_status("warn", "No nameservers found in /etc/resolv.conf.")

    # Test direct queries to public DNS with nslookup/dig
    if target and has_command("nslookup"):
        for dns_ip, dns_name in PUBLIC_DNS:
            rc, out, _ = run_cmd(["nslookup", target, dns_ip], timeout=10)
            if rc == 0 and "NXDOMAIN" not in out and "can't find" not in out.lower():
                print_status("pass", f"nslookup via {dns_name} ({dns_ip}): OK")
            else:
                print_status("warn", f"nslookup via {dns_name} ({dns_ip}): failed or NXDOMAIN")


def _check_http(results, target):
    for scheme in ["https", "http"]:
        url = f"{scheme}://{target}"
        try:
            req = urllib.request.Request(url, method="HEAD")
            req.add_header("User-Agent", "NSG-Troubleshooter/1.0")
            resp = urllib.request.urlopen(req, timeout=10)
            print_status("pass", f"{scheme.upper()} {target}: status {resp.status}")
            return  # Success — no need to test further
        except urllib.error.HTTPError as e:
            # Server responded (even with an error code), so HTTP is working
            print_status("pass", f"{scheme.upper()} {target}: status {e.code} (server responded)")
            return
        except urllib.error.URLError as e:
            print_status("info", f"{scheme.upper()} {target}: {e.reason}")
        except OSError as e:
            print_status("info", f"{scheme.upper()} {target}: {e}")

    results["status"] = "warn"
    results["issues"].append(
        f"Cannot reach {target} over HTTP or HTTPS. The target may not run a web server."
    )
    print_status("warn", f"No HTTP/HTTPS response from {target}.")
