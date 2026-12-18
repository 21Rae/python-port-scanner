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

# --- Imports: tools this script borrows from Python and from termcolor ------
import argparse  # reads command-line options like -t and -p
import socket  # makes network connections (part of Python's standard library)
import sys  # lets us exit the program with a status code
from concurrent.futures import ThreadPoolExecutor, as_completed  # runs many port checks at once
from datetime import datetime  # gets the current time for the scan header

from termcolor import colored  # wraps text in colour codes for the terminal

# --- Settings ---------------------------------------------------------------
CONNECT_TIMEOUT = 0.3  # seconds to wait for a TCP connection (as in the course)
BANNER_TIMEOUT = 1.0  # seconds to wait for an open port to say something
MAX_PORT = 65535  # highest valid TCP port number
MAX_THREADS = 100  # cap on parallel connections, to stay polite


# --- Step 1: read a banner from an open connection --------------------------
def get_banner(sock):  # takes a socket that is already connected
    """Read up to 1024 bytes from the socket and return them as clean text."""
    # recv(1024): read up to 1024 bytes the service sent us.
    # decode(errors="ignore"): turn bytes into text, dropping any bad bytes.
    # strip(): remove spaces and newlines (like "\r\n") from both ends.
    return sock.recv(1024).decode(errors="ignore").strip()


# --- Step 2: check one port --------------------------------------------------
def scan_port(ip, port):  # ip is an address like "127.0.0.1", port is a number
    """Try to connect to one port.

    Returns (port, banner) if the port is open (banner may be ""),
    or None if the port is closed, filtered, or timed out.
    """
    try:  # anything inside here might fail; failures jump to "except" below
        # Open a TCP connection; "with" closes the socket for us when done.
        with socket.create_connection((ip, port), timeout=CONNECT_TIMEOUT) as sock:
            try:  # reaching this line means the connection worked: port is open
                sock.settimeout(BANNER_TIMEOUT)  # give the service longer to greet us
                banner = get_banner(sock)  # read whatever the service says first
            except OSError:  # the service stayed silent (timeout) or hung up
                banner = ""  # normal for e.g. web servers; the port is still open
            return port, banner  # report success: the port number and its banner
    except OSError:  # refused, timed out or unreachable: all mean "not open"
        return None  # None tells the caller "nothing to report for this port"


# --- Step 3: print one result -----------------------------------------------
def report(port, banner):  # called once for every open port we find
    """Print an open port in green, with its banner if it gave one."""
    if banner:  # an empty string counts as False, so this means "we got a banner"
        first_line = banner.splitlines()[0]  # long banners: keep only the first line
        print(colored(f"[+] Port {port} open : {first_line}", "green"))  # port + banner
    else:  # no banner came back
        print(colored(f"[+] Port {port} open", "green"))  # just the port


# --- Step 4: scan every port on one target -----------------------------------
def scan(target, ports, threads=1):  # threads=1 means one port at a time, like the course
    """Resolve the target, print a header, then check ports 1..ports."""
    try:  # resolving a name can fail if it doesn't exist
        ip = socket.gethostbyname(target)  # turn "scanme.nmap.org" into an IP address
    except socket.gaierror:  # gaierror = "get address info error": unknown name
        print(colored(f"[-] Could not resolve '{target}'. Skipping it.", "red"))  # explain
        return  # stop scanning this target; main() moves on to the next one

    print()  # blank line to separate this target's results from the last one
    print(colored(f"=== Scanning {target} ({ip}) ===", "cyan", attrs=["bold"]))  # header
    print(f"Ports 1-{ports}, {threads} thread(s), started {datetime.now():%H:%M:%S}")  # details

    # FIX from the course code: range(1, ports) stops at ports - 1, so port N
    # itself was never scanned. range(1, ports + 1) includes port N.
    port_list = range(1, ports + 1)  # every port number from 1 up to and including N

    open_ports = []  # we'll collect open port numbers here for the summary
    executor = ThreadPoolExecutor(max_workers=threads)  # a pool of worker threads
    try:  # Ctrl+C can happen anywhere in here, and we want to catch it
        # submit() queues scan_port for each port and returns a "future":
        # a placeholder for a result that will arrive later.
        futures = [executor.submit(scan_port, ip, port) for port in port_list]
        for future in as_completed(futures):  # take each future as soon as it finishes
            result = future.result()  # get what scan_port returned: a tuple or None
            if result:  # None counts as False, so this means "the port was open"
                report(*result)  # *result unpacks (port, banner) into two arguments
                open_ports.append(result[0])  # remember the port number for the summary
    except KeyboardInterrupt:  # the user pressed Ctrl+C
        executor.shutdown(wait=False, cancel_futures=True)  # drop ports not yet scanned
        raise  # pass the Ctrl+C up to the bottom of the file, which prints a message
    executor.shutdown()  # all done: tidy up the worker threads

    if open_ports:  # at least one port was open
        summary = ", ".join(str(p) for p in sorted(open_ports))  # e.g. "22, 80, 443"
        print(f"Done. {len(open_ports)} open port(s) on {target}: {summary}")  # final line
    else:  # nothing was open
        print(f"Done. No open ports found on {target} in range 1-{ports}.")  # say so


# --- Step 5: getting input from the user ------------------------------------
def parse_targets(text):  # text is what the user typed, e.g. "127.0.0.1, scanme.nmap.org"
    """Split "127.0.0.1, scanme.nmap.org" into ["127.0.0.1", "scanme.nmap.org"]."""
    # split(","): cut at each comma. strip(): trim spaces around each name.
    # "if t.strip()": skip empty pieces, e.g. from a trailing comma.
    return [t.strip() for t in text.split(",") if t.strip()]


def parse_port_count(text):  # text is what the user typed for the port count
    """Turn the user's text into a valid port count, or raise ValueError."""
    ports = int(text)  # convert to a whole number; "abc" or "12.5" raise ValueError
    if not 1 <= ports <= MAX_PORT:  # check it's between 1 and 65535
        raise ValueError(f"must be between 1 and {MAX_PORT}")  # treat it like bad input
    return ports  # the number is valid, hand it back


def get_args():  # reads optional command-line arguments (all can be left out)
    """Read optional command-line arguments (all of them can be left out)."""
    parser = argparse.ArgumentParser(  # create the argument reader
        description="Simple TCP connect port scanner with banner grabbing. "  # shown by --help
                    "Only scan hosts you are authorized to test."  # joined onto the line above
    )  # end of ArgumentParser(...)
    parser.add_argument("-t", "--targets",  # option for the target list
                        help='target(s), comma-separated, e.g. "127.0.0.1, scanme.nmap.org"')  # --help text
    parser.add_argument("-p", "--ports",  # option for how many ports to scan
                        help=f"scan ports 1 through this number (max {MAX_PORT})")  # --help text
    parser.add_argument("--threads", type=int, default=1,  # option for speed; must be a number
                        help=f"ports to check at the same time (1-{MAX_THREADS}, default 1)")  # --help text
    return parser.parse_args()  # read the real command line and return the results


# --- Step 6: tie it all together --------------------------------------------
def main():  # the starting point of the program
    args = get_args()  # read any command-line options the user gave

    # Use -t if it was given; otherwise ("or") ask the user to type the targets.
    targets_text = args.targets or input("[*] Enter target(s) to scan (split with ,): ")
    targets = parse_targets(targets_text)  # turn the text into a clean list of names
    if not targets:  # the list is empty, e.g. the user just pressed Enter
        print(colored("[-] No targets given.", "red"))  # explain the problem
        sys.exit(1)  # quit; exit code 1 means "something went wrong"

    # Use -p if it was given; otherwise ask the user to type a number.
    ports_text = args.ports or input(f"[*] Enter how many ports to scan (1-{MAX_PORT}): ")
    try:  # converting the text to a number might fail
        ports = parse_port_count(ports_text)  # check and convert the port count
    except ValueError:  # it wasn't a whole number from 1 to 65535
        print(colored(f"[-] Invalid port number '{ports_text}'. "  # explain the problem...
                      f"Use a whole number from 1 to {MAX_PORT}.", "red"))  # ...and how to fix it
        sys.exit(1)  # quit with an error code

    threads = max(1, min(args.threads, MAX_THREADS))  # keep threads between 1 and 100

    for target in targets:  # go through the targets one by one
        scan(target, ports, threads)  # scan ports 1..ports on this target


if __name__ == "__main__":  # true only when you run this file directly, not when imported
    try:  # watch for Ctrl+C anywhere in the program
        main()  # run the scanner
    except KeyboardInterrupt:  # the user pressed Ctrl+C
        print(colored("\n[!] Scan stopped by user.", "yellow"))  # exit politely, no traceback
        sys.exit(130)  # 130 is the conventional exit code for Ctrl+C
