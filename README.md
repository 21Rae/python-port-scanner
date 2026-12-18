# Python Port Scanner

A beginner-friendly command-line **TCP port scanner with banner grabbing**, built
as a cybersecurity practice project (ethical hacking track, Zero To Mastery style).

It checks which TCP ports are open on one or more targets, then reads the first
message each open port sends back (its *banner*). Banners often name the software
and version, e.g. `SSH-2.0-OpenSSH_8.9`. This is the **reconnaissance** step of
a penetration test.

> ⚠️ **Legal and ethical use only.** Scan only machines you own or have
> explicit written permission to test. Scanning other people's systems without
> permission can be illegal. `scanme.nmap.org` is a host the Nmap project
> provides so people can practise scanning it legally. Go easy on it.

## Features

- Scan one target or several (`127.0.0.1, scanme.nmap.org`)
- Scan ports `1` through `N`, **including** port N
- Grabs service banners from open ports
- Coloured output: green for open ports, red for errors
- Handles bad hostnames, bad port numbers and Ctrl+C cleanly
- Optional command-line arguments (`-t`, `-p`) instead of prompts
- Optional multithreading (`--threads`, capped at 100) for much faster scans

## Setup

Requires **Python 3.10+**.

```bash
python -m venv venv
# Windows:      venv\Scripts\activate
# macOS/Linux:  source venv/bin/activate
pip install -r requirements.txt
```

## Usage

> 📖 For the full guide (every option, output explained, troubleshooting,
> FAQ), see **[USAGE.md](USAGE.md)**.

**Interactive mode**, where the script asks you for everything:

```
$ python port_scanner.py
[*] Enter target(s) to scan (split with ,): 127.0.0.1, scanme.nmap.org
[*] Enter how many ports to scan (1-65535): 100
```

**Command-line mode**, where you pass everything up front:

```bash
python port_scanner.py -t "scanme.nmap.org" -p 1000
python port_scanner.py -t "127.0.0.1, scanme.nmap.org" -p 1024 --threads 50
python port_scanner.py --help
```

Example output:

```
=== Scanning scanme.nmap.org (45.33.32.156) ===
Ports 1-100, 50 thread(s), started 14:02:11
[+] Port 22 open : SSH-2.0-OpenSSH_6.6.1p1 Ubuntu-2ubuntu2.13
[+] Port 80 open
Done. 2 open port(s) on scanme.nmap.org: 22, 80
```

Port 80 shows no banner because web servers wait for the client to send a
request before they say anything. The port is still open.

## How it works

| Function | Job |
|---|---|
| `main()` | Reads arguments or prompts, validates them, scans each target |
| `scan(target, ports)` | Resolves the hostname to an IP, prints a header, checks every port |
| `scan_port(ip, port)` | Tries a TCP connection with a 0.3 s timeout. If it connects, the port is open, so it tries to read a banner |
| `get_banner(sock)` | Reads up to 1024 bytes and decodes them safely (`errors="ignore"`) |

This is a **TCP connect scan**: it makes a normal, full connection to each port,
the same way a browser or SSH client would. It does not use raw packets,
SYN/stealth scanning or evasion techniques. That makes it simple and needs no admin
rights, but it is also easy for the target to notice and log.

### Bug fixed from the original course code

The course looped over `range(1, ports)`. Python's `range` stops *before* its
end value, so port N was never scanned. This version uses `range(1, ports + 1)`.

### Why threads make it faster

Most of a scan is spent **waiting**: up to 0.3 s for every closed or filtered
port. With one thread, 1000 such ports can take about 5 minutes. With 50 threads,
50 ports wait at the same time, so the scan finishes in seconds. The thread
count is capped at 100 to avoid flooding the target or your own network.

## Ideas for next steps

- Scan a custom range or list of ports (`-p 20-25,80,443`)
- Send a small HTTP request to web ports to get the `Server:` header
- Save the results to a CSV or JSON file
- Compare grabbed versions against a CVE database
