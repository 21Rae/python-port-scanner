"""
port_scanner.py - a beginner-friendly TCP port scanner with banner grabbing.

Recon step of a penetration test: find which TCP ports are open on a target,
and ask each open port "who are you?" by reading the first thing it says
(its *banner*), which often names the software and version.

ONLY scan machines you own or have written permission to test.
scanme.nmap.org is a host the Nmap project explicitly allows you to scan.

How it works (TCP "connect" scan):
    We ask the operating system to make a normal, full TCP connection to each
    port. If the connection succeeds, the port is open. If it is refused or
    times out, it is closed or filtered. No raw packets, no stealth tricks.
"""

import argparse
import socket
import sys
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime

from termcolor import colored

# --- Settings ---------------------------------------------------------------
CONNECT_TIMEOUT = 0.3   # seconds to wait for a TCP connection (as in the course)
BANNER_TIMEOUT = 1.0    # seconds to wait for an open port to say something
MAX_PORT = 65535        # highest valid TCP port number
MAX_THREADS = 100       # cap on parallel connections, to stay polite


# --- Step 1: read a banner from an open connection --------------------------
def get_banner(sock):
    """Read up to 1024 bytes from the socket and return them as clean text.

    errors="ignore" drops any bytes that aren't valid text instead of
    crashing, and strip() removes trailing newlines like "\\r\\n".
    """
    return sock.recv(1024).decode(errors="ignore").strip()


# --- Step 2: check one port --------------------------------------------------
def scan_port(ip, port):
    """Try to connect to one port.

    Returns (port, banner) if the port is open (banner may be ""),
    or None if the port is closed, filtered, or timed out.
    """
    try:
        # create_connection() opens a TCP socket and connects in one call.
        # The "with" block guarantees the socket is closed afterwards,
        # even if an error happens inside it.
        with socket.create_connection((ip, port), timeout=CONNECT_TIMEOUT) as sock:
            # If we reach this line, the connection worked: the port is open.
            try:
                # Give the service a bit longer to send its greeting.
                sock.settimeout(BANNER_TIMEOUT)
                banner = get_banner(sock)
            except OSError:
                # Many services (e.g. web servers) wait for US to talk first,
                # so silence (a timeout) is normal. The port is still open.
                banner = ""
            return port, banner
    except OSError:
        # Connection refused, timed out, unreachable... all mean "not open".
        # (socket.timeout and ConnectionRefusedError are both OSErrors.)
        return None


# --- Step 3: print one result -----------------------------------------------
def report(port, banner):
    """Print an open port in green, with its banner if it gave one."""
    if banner:
        # Some banners are several lines long; show only the first line.
        first_line = banner.splitlines()[0]
        print(colored(f"[+] Port {port} open : {first_line}", "green"))
    else:
        print(colored(f"[+] Port {port} open", "green"))


# --- Step 4: scan every port on one target -----------------------------------
def scan(target, ports, threads=1):
    """Resolve the target, print a header, then check ports 1..ports.

    threads=1 checks one port at a time (like the original course code).
    More threads check several ports at once, which is much faster because
    most of the time is spent *waiting* for timeouts, not computing.
    """
    try:
        # Turn a hostname like "scanme.nmap.org" into an IP address.
        ip = socket.gethostbyname(target)
    except socket.gaierror:
        # gaierror = "get address info error": the name couldn't be resolved.
        print(colored(f"[-] Could not resolve '{target}'. Skipping it.", "red"))
        return

    print()
    print(colored(f"=== Scanning {target} ({ip}) ===", "cyan", attrs=["bold"]))
    print(f"Ports 1-{ports}, {threads} thread(s), started {datetime.now():%H:%M:%S}")

    # FIX from the course code: range(1, ports) stops at ports - 1, so port N
    # itself was never scanned. range(1, ports + 1) includes port N.
    port_list = range(1, ports + 1)

    open_ports = []
    executor = ThreadPoolExecutor(max_workers=threads)
    try:
        # Hand every port to the pool. Each submit() returns a "future":
        # a placeholder for a result that will arrive later.
        futures = [executor.submit(scan_port, ip, port) for port in port_list]

        # as_completed() gives us each future as soon as it finishes,
        # so open ports are printed live instead of all at the end.
        for future in as_completed(futures):
            result = future.result()
            if result:
                report(*result)
                open_ports.append(result[0])
    except KeyboardInterrupt:
        # Throw away ports that haven't been scanned yet, then let main()
        # handle the Ctrl+C message.
        executor.shutdown(wait=False, cancel_futures=True)
        raise
    executor.shutdown()

    # With threads, results can arrive out of order, so sort the summary.
    if open_ports:
        summary = ", ".join(str(p) for p in sorted(open_ports))
        print(f"Done. {len(open_ports)} open port(s) on {target}: {summary}")
    else:
        print(f"Done. No open ports found on {target} in range 1-{ports}.")


# --- Step 5: getting input from the user ------------------------------------
def parse_targets(text):
    """Split "127.0.0.1, scanme.nmap.org" into ["127.0.0.1", "scanme.nmap.org"]."""
    # strip() removes spaces around each name; "if t.strip()" drops empty
    # entries caused by things like a trailing comma.
    return [t.strip() for t in text.split(",") if t.strip()]


def parse_port_count(text):
    """Turn the user's text into a valid port count, or raise ValueError."""
    ports = int(text)  # raises ValueError for things like "abc" or "12.5"
    if not 1 <= ports <= MAX_PORT:
        raise ValueError(f"must be between 1 and {MAX_PORT}")
    return ports


def get_args():
    """Read optional command-line arguments (all of them can be left out)."""
    parser = argparse.ArgumentParser(
        description="Simple TCP connect port scanner with banner grabbing. "
                    "Only scan hosts you are authorized to test."
    )
    parser.add_argument("-t", "--targets",
                        help='target(s), comma-separated, e.g. "127.0.0.1, scanme.nmap.org"')
    parser.add_argument("-p", "--ports",
                        help=f"scan ports 1 through this number (max {MAX_PORT})")
    parser.add_argument("--threads", type=int, default=1,
                        help=f"ports to check at the same time (1-{MAX_THREADS}, default 1)")
    return parser.parse_args()


# --- Step 6: tie it all together --------------------------------------------
def main():
    args = get_args()

    # Use the command-line value if given, otherwise ask interactively.
    targets_text = args.targets or input("[*] Enter target(s) to scan (split with ,): ")
    targets = parse_targets(targets_text)
    if not targets:
        print(colored("[-] No targets given.", "red"))
        sys.exit(1)

    ports_text = args.ports or input(f"[*] Enter how many ports to scan (1-{MAX_PORT}): ")
    try:
        ports = parse_port_count(ports_text)
    except ValueError:
        print(colored(f"[-] Invalid port number '{ports_text}'. "
                      f"Use a whole number from 1 to {MAX_PORT}.", "red"))
        sys.exit(1)

    # Keep the thread count within a sensible range.
    threads = max(1, min(args.threads, MAX_THREADS))

    for target in targets:
        scan(target, ports, threads)


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        # Ctrl+C: exit politely instead of showing a long traceback.
        print(colored("\n[!] Scan stopped by user.", "yellow"))
        sys.exit(130)  # 130 is the conventional exit code for Ctrl+C
