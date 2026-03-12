"""Layer 6 — Presentation: SSL/TLS certificate validation, encryption checks."""

import ssl
import socket
import datetime
from ..utils import get_os, run_cmd, has_command, print_status, print_layer_header


def check(target=None):
    print_layer_header(6, "Presentation")
    results = {"layer": 6, "name": "Presentation", "status": "pass", "issues": []}

    if not target:
        print_status("skip", "No target specified — skipping SSL/TLS checks.")
        results["status"] = "skip"
        return results

    # ── SSL/TLS handshake ────────────────────────────────────────────
    _check_tls(results, target)

    if results["status"] == "pass":
        print_status("pass", "Presentation layer checks passed.")

    return results


def _check_tls(results, target):
    print_status("info", f"Testing TLS connection to {target}:443...")

    try:
        context = ssl.create_default_context()
        with socket.create_connection((target, 443), timeout=10) as sock:
            with context.wrap_socket(sock, server_hostname=target) as ssock:
                cert = ssock.getpeercert()
                protocol = ssock.version()
                cipher = ssock.cipher()

                print_status("pass", f"TLS handshake successful ({protocol})")
                if cipher:
                    print_status("info", f"  Cipher: {cipher[0]}")

                # Check certificate validity
                if cert:
                    not_after = cert.get("notAfter", "")
                    if not_after:
                        try:
                            expiry = datetime.datetime.strptime(
                                not_after, "%b %d %H:%M:%S %Y %Z"
                            )
                            days_left = (expiry - datetime.datetime.utcnow()).days
                            if days_left < 0:
                                results["status"] = "fail"
                                results["issues"].append(
                                    f"SSL certificate for {target} expired {abs(days_left)} days ago."
                                )
                                print_status("fail", f"  Certificate EXPIRED ({abs(days_left)} days ago)")
                            elif days_left < 30:
                                results["status"] = "warn"
                                results["issues"].append(
                                    f"SSL certificate for {target} expires in {days_left} days."
                                )
                                print_status("warn", f"  Certificate expires in {days_left} days")
                            else:
                                print_status("pass", f"  Certificate valid for {days_left} more days")
                        except ValueError:
                            print_status("info", f"  Certificate expiry: {not_after}")

                    subject = dict(x[0] for x in cert.get("subject", ()))
                    cn = subject.get("commonName", "N/A")
                    print_status("info", f"  Subject CN: {cn}")

    except ssl.SSLCertVerificationError as e:
        results["status"] = "fail"
        results["issues"].append(f"SSL certificate verification failed for {target}: {e}")
        print_status("fail", f"Certificate verification failed: {e}")
    except ssl.SSLError as e:
        results["status"] = "fail"
        results["issues"].append(f"TLS handshake failed with {target}: {e}")
        print_status("fail", f"TLS error: {e}")
    except socket.timeout:
        results["status"] = "warn"
        results["issues"].append(f"TLS connection to {target}:443 timed out.")
        print_status("warn", "TLS connection timed out.")
    except ConnectionRefusedError:
        print_status("info", f"Port 443 not open on {target} — no TLS service.")
    except OSError as e:
        results["status"] = "warn"
        results["issues"].append(f"Could not connect to {target}:443: {e}")
        print_status("warn", f"Connection failed: {e}")

    # ── Also try openssl if available for extra detail ────────────────
    if has_command("openssl"):
        rc, out, _ = run_cmd(
            f"echo | openssl s_client -connect {target}:443 -servername {target} 2>/dev/null | "
            f"openssl x509 -noout -dates -subject 2>/dev/null",
            timeout=15,
        )
        if rc == 0 and out:
            for line in out.splitlines():
                line = line.strip()
                if line:
                    print_status("info", f"  [openssl] {line}")
