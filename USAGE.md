# Port Scanner — User Guide

The complete guide to installing, running and understanding `port_scanner.py`.
For a short overview of the project, see [README.md](README.md).

---

## Contents

1. [Before you start: the rules](#1-before-you-start-the-rules)
2. [What the tool does](#2-what-the-tool-does)
3. [Requirements](#3-requirements)
4. [Installation](#4-installation)
5. [Quick start](#5-quick-start)
6. [Two ways to run it](#6-two-ways-to-run-it)
7. [Options reference](#7-options-reference)
8. [Entering targets](#8-entering-targets)
9. [Choosing how many ports to scan](#9-choosing-how-many-ports-to-scan)
10. [Using threads to scan faster](#10-using-threads-to-scan-faster)
11. [Reading the output](#11-reading-the-output)
12. [Banners: what they are and what they tell you](#12-banners-what-they-are-and-what-they-tell-you)
13. [Stopping a scan](#13-stopping-a-scan)
14. [Error messages](#14-error-messages)
15. [Exit codes](#15-exit-codes)
16. [Changing the settings](#16-changing-the-settings)
17. [Practice targets](#17-practice-targets)
18. [Troubleshooting](#18-troubleshooting)
19. [How it works under the hood](#19-how-it-works-under-the-hood)
20. [Limitations](#20-limitations)
21. [FAQ](#21-faq)
22. [Cheat sheet](#22-cheat-sheet)

---

## 1. Before you start: the rules

> ⚠️ **Only scan machines you own or have explicit written permission to test.**

Port scanning someone else's computer, server or network without permission can
break the law in many countries. It can also get your internet connection
reported or blocked. Safe options are:

- **Your own computer**: `127.0.0.1` or `localhost`
- **Machines on your own home lab network** that you set up yourself
- **`scanme.nmap.org`**: a server the Nmap project runs specifically so people
  can practise scanning it. Keep scans small and don't run them over and over.
- **Lab platforms** such as TryHackMe or Hack The Box, but only for the machines
  they assign to you, and while connected to their VPN

When in doubt, don't scan.

---

## 2. What the tool does

`port_scanner.py` answers two questions about a computer on a network:

1. **Which TCP ports are open?** A port is like a numbered door. An open door
   means some program (a web server, SSH, a database…) is listening there.
2. **What is listening behind each open door?** The tool reads the first message
   the program sends (its **banner**). Banners often include the software name and
   version, e.g. `SSH-2.0-OpenSSH_8.9`.

This is the **reconnaissance** step of a penetration test: before testing a
system, you map out what is running on it.

---

## 3. Requirements

| Requirement | Details |
|---|---|
| Python | **3.10 or newer**. Check with `python --version` |
| Package | `termcolor` (installed from `requirements.txt`) |
| Operating system | Windows, macOS or Linux |
| Permissions | No admin/root rights needed |

---

## 4. Installation

### 4.1 Get the code

```bash
git clone https://github.com/21Rae/python-port-scanner.git
cd python-port-scanner
```

Or download the ZIP from GitHub (**Code → Download ZIP**) and unzip it.

### 4.2 Create a virtual environment (recommended)

A virtual environment keeps this project's packages separate from the rest of
your computer.

```bash
python -m venv venv
```

Activate it:

| System | Command |
|---|---|
| Windows (PowerShell) | `venv\Scripts\Activate.ps1` |
| Windows (Command Prompt) | `venv\Scripts\activate.bat` |
| macOS / Linux | `source venv/bin/activate` |

Your prompt will start with `(venv)` when it's active. Run `deactivate` to leave it.

> On Windows, if PowerShell says running scripts is disabled, run
> `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned` once, then try again.

### 4.3 Install the dependency

```bash
pip install -r requirements.txt
```

### 4.4 Check it works

```bash
python port_scanner.py --help
```

You should see the usage text. On macOS/Linux you may need `python3` instead of
`python`.

---

## 5. Quick start

Scan the first 1000 ports on your own computer:

```bash
python port_scanner.py -t 127.0.0.1 -p 1000 --threads 50
```

Scan the practice server:

```bash
python port_scanner.py -t scanme.nmap.org -p 100 --threads 50
```

---

## 6. Two ways to run it

### 6.1 Interactive mode (prompts)

Run the script with no options and it will ask you questions:

```
$ python port_scanner.py
[*] Enter target(s) to scan (split with ,): 127.0.0.1
[*] Enter how many ports to scan (1-65535): 100
```

Good for when you're learning or don't remember the options.

### 6.2 Command-line mode (options)

Give everything up front:

```bash
python port_scanner.py -t 127.0.0.1 -p 100
```

Good for repeating scans, copying commands from notes, or using the tool in
scripts.

### 6.3 Mixing the two

You can give some options and be prompted for the rest. For example, this asks
only for the port count:

```bash
python port_scanner.py -t 127.0.0.1
```

> `--threads` is never prompted for. If you leave it out, the scanner uses 1 thread.

---

## 7. Options reference

```
usage: port_scanner.py [-h] [-t TARGETS] [-p PORTS] [--threads THREADS]
```

| Option | Short | Value | Default | Description |
|---|---|---|---|---|
| `--targets` | `-t` | text | *(prompted)* | One or more targets, separated by commas |
| `--ports` | `-p` | whole number, 1–65535 | *(prompted)* | Scan ports 1 through this number |
| `--threads` | — | whole number | `1` | How many ports to check at the same time. Values below 1 become 1, above 100 become 100 |
| `--help` | `-h` | — | — | Show the usage text and exit |

**Quoting:** if your target list contains spaces, wrap it in quotes:

```bash
python port_scanner.py -t "127.0.0.1, scanme.nmap.org" -p 100
```

---

## 8. Entering targets

A target can be:

| Type | Example |
|---|---|
| IPv4 address | `192.168.1.10` |
| Hostname | `scanme.nmap.org` |
| Your own machine | `127.0.0.1` or `localhost` |

**Several targets:** separate them with commas. Spaces around each target are
ignored, and empty entries (from extra commas) are skipped, so all of these work:

```
127.0.0.1,scanme.nmap.org
127.0.0.1, scanme.nmap.org
 127.0.0.1 , scanme.nmap.org ,
```

Targets are scanned **one after another**, in the order you typed them.

**Not supported:** IP ranges (`192.168.1.1-50`), CIDR blocks (`192.168.1.0/24`)
and IPv6 addresses. List each target separately instead.

**Bad hostnames:** if a name can't be found, the scanner prints an error, skips
it, and carries on with the remaining targets.

---

## 9. Choosing how many ports to scan

The scanner always starts at port 1 and goes up to the number you enter,
**including** that number. Entering `1000` scans ports 1, 2, 3 … 1000.

Useful values:

| Value | What it covers |
|---|---|
| `100` | Quick look. Includes FTP (21), SSH (22), Telnet (23), SMTP (25), DNS (53), HTTP (80) |
| `1024` | All "well-known" ports, where most standard services live |
| `10000` | Also catches common extras like 3306 (MySQL), 3389 (Remote Desktop), 5432 (PostgreSQL), 8080 (alternate HTTP) |
| `65535` | Every TCP port. Slow; use plenty of threads |

The value must be a **whole number from 1 to 65535**. Anything else (`abc`, `0`,
`12.5`, `70000`) is rejected with an error message.

> You can't choose a custom range such as `20-25` or a list such as `22,80,443`.
> See [Limitations](#20-limitations).

---

## 10. Using threads to scan faster

### Why scanning is slow

For every closed or silent port, the scanner waits up to **0.3 seconds** before
giving up. One port at a time, that adds up:

| Ports | Approximate worst-case time with 1 thread |
|---|---|
| 100 | 30 seconds |
| 1,000 | 5 minutes |
| 65,535 | 5.5 hours |

### What threads do

With `--threads 50`, the scanner checks 50 ports **at the same time**. Because
almost all the time is spent *waiting*, this is roughly 50× faster.

| Ports | Approximate time with 50 threads |
|---|---|
| 1,000 | 6 seconds |
| 65,535 | 7 minutes |

### Recommended values

| Situation | Threads |
|---|---|
| Learning how it works, watching ports one by one | `1` (default) |
| Your own computer or home lab | `50`–`100` |
| `scanme.nmap.org` or remote hosts | `20`–`50`. Be polite |

The maximum is **100**. Higher values are lowered to 100 automatically to avoid
flooding the target or your own network.

### Output order

With more than one thread, open ports may print **slightly out of order**
(e.g. 445 before 135), because whichever check finishes first prints first. The
**summary line at the end is always sorted.**

---

## 11. Reading the output

Example:

```
=== Scanning scanme.nmap.org (45.33.32.156) ===
Ports 1-100, 50 thread(s), started 14:02:11
[+] Port 22 open : SSH-2.0-OpenSSH_6.6.1p1 Ubuntu-2ubuntu2.13
[+] Port 80 open
Done. 2 open port(s) on scanme.nmap.org: 22, 80
```

Line by line:

| Line | Colour | Meaning |
|---|---|---|
| `=== Scanning scanme.nmap.org (45.33.32.156) ===` | cyan, bold | The target you typed, and the IP address it resolved to |
| `Ports 1-100, 50 thread(s), started 14:02:11` | normal | The scan settings and the time it began |
| `[+] Port 22 open : SSH-2.0-…` | green | An open port **with** a banner |
| `[+] Port 80 open` | green | An open port that sent **no** banner (still open) |
| `Done. 2 open port(s) …: 22, 80` | normal | Summary of every open port, sorted |
| `Done. No open ports found …` | normal | Nothing was open in that range |
| `[-] …` | red | An error (see [Error messages](#14-error-messages)) |
| `[!] Scan stopped by user.` | yellow | You pressed Ctrl+C |

**Closed ports are not printed.** Only open ports appear.

**Symbols:** `[*]` = question/prompt, `[+]` = found something, `[-]` = error,
`[!]` = warning.

**No colours?** Colours are switched off when output is saved to a file, when
your terminal doesn't support them, or when the `NO_COLOR` environment variable
is set. The text is the same either way.

---

## 12. Banners: what they are and what they tell you

When a connection opens, some services immediately introduce themselves. The
scanner waits up to **1 second** for that greeting and shows its **first line**.

### Services that usually send a banner

| Port | Service | Example banner |
|---|---|---|
| 21 | FTP | `220 (vsFTPd 3.0.3)` |
| 22 | SSH | `SSH-2.0-OpenSSH_8.9p1 Ubuntu-3` |
| 25 | SMTP (email) | `220 mail.example.com ESMTP Postfix` |
| 110 | POP3 | `+OK Dovecot ready.` |
| 3306 | MySQL | Partly unreadable, often includes a version like `8.0.35` |

### Services that usually don't

Web servers (80, 443, 8080), Windows services (135, 445) and many others wait
for *you* to speak first, so they show as open with no banner. **No banner does
not mean the port is closed.** Port 443 (HTTPS) also expects an encrypted
connection, so it never sends a readable greeting.

### Why banners matter

A banner like `OpenSSH_6.6.1p1` tells a tester the exact software version. They
can then look that version up in vulnerability databases (search "OpenSSH 6.6.1
CVE"). This is also why system administrators often hide or change banners.
**A banner can be faked, so treat it as a hint, not proof.**

---

## 13. Stopping a scan

Press **Ctrl+C** at any time, during a prompt or in the middle of a scan.

```
[!] Scan stopped by user.
```

The scanner stops within about a second, skips any ports it hasn't checked yet,
and exits without a traceback. Results printed before you pressed Ctrl+C stay on
screen. If you gave several targets, the remaining ones are not scanned.

---

## 14. Error messages

| Message | Cause | Fix |
|---|---|---|
| `[-] Could not resolve 'NAME'. Skipping it.` | The hostname doesn't exist, is misspelled, or you're offline | Check the spelling and your internet connection. Try `ping NAME` |
| `[-] Invalid port number 'X'. Use a whole number from 1 to 65535.` | The port count wasn't a whole number in range | Enter something like `100` or `1024` |
| `[-] No targets given.` | You pressed Enter without typing a target, or typed only commas | Enter at least one IP or hostname |
| `error: argument --threads: invalid int value: 'X'` | `--threads` was given something that isn't a whole number | Use e.g. `--threads 50` |
| `ModuleNotFoundError: No module named 'termcolor'` | The dependency isn't installed (or your venv isn't active) | Activate your venv, then `pip install -r requirements.txt` |

---

## 15. Exit codes

When the program finishes, it returns a number to the shell. This is useful in
scripts.

| Code | Meaning |
|---|---|
| `0` | Finished normally (even if no ports were open or a hostname was skipped) |
| `1` | Bad input: no targets, or an invalid port count |
| `2` | Bad command-line option (e.g. `--threads abc` or an unknown flag) |
| `130` | Stopped with Ctrl+C |

Check it after a run:

| Shell | Command |
|---|---|
| PowerShell | `$LASTEXITCODE` |
| Command Prompt | `echo %ERRORLEVEL%` |
| macOS / Linux / Git Bash | `echo $?` |

---

## 16. Changing the settings

Four settings live near the top of `port_scanner.py`. Edit the numbers and save:

```python
CONNECT_TIMEOUT = 0.3  # seconds to wait for a TCP connection
BANNER_TIMEOUT = 1.0   # seconds to wait for an open port to say something
MAX_PORT = 65535       # highest valid TCP port number
MAX_THREADS = 100      # cap on parallel connections
```

| Setting | Raise it if… | Lower it if… |
|---|---|---|
| `CONNECT_TIMEOUT` | Remote hosts are far away or slow and you think you're **missing** open ports (try `1.0`) | You're scanning your own fast network and want more speed |
| `BANNER_TIMEOUT` | Services are slow to send their greeting | You don't care about banners and want faster results on open ports |
| `MAX_THREADS` | Only for your own lab, and only if you understand the load it creates | Your network or router struggles |

Leave `MAX_PORT` alone: 65535 is the highest port number TCP allows.

---

## 17. Practice targets

### Your own computer

```bash
python port_scanner.py -t 127.0.0.1 -p 10000 --threads 100
```

On Windows you'll usually see 135 and 445 (built-in Windows services). On
macOS/Linux you may see few or none.

### Start your own services to scan

Open a second terminal and start Python's built-in web server:

```bash
python -m http.server 8000 --bind 127.0.0.1
```

Then scan, and port 8000 will appear as open (no banner, because it's a web
server). Press Ctrl+C in the second terminal to stop it.

To see a **banner**, save this as `fake_service.py` and run it in a second
terminal:

```python
import socket

server = socket.socket()
server.bind(("127.0.0.1", 2222))
server.listen()
print("Fake SSH service on port 2222, press Ctrl+C to stop")
while True:
    client, _ = server.accept()
    client.sendall(b"SSH-2.0-OpenSSH_8.9 PracticeServer\r\n")
    client.close()
```

```bash
python port_scanner.py -t 127.0.0.1 -p 2222 --threads 100
```

```
[+] Port 2222 open : SSH-2.0-OpenSSH_8.9 PracticeServer
```

### scanme.nmap.org

```bash
python port_scanner.py -t scanme.nmap.org -p 100 --threads 20
```

Keep it small and occasional. It's a shared, free service.

---

## 18. Troubleshooting

**`python` is not recognised / opens the Microsoft Store (Windows)**
Install Python from python.org and tick **"Add python.exe to PATH"** during
setup, or try `py port_scanner.py`.

**A scan of my own computer is slower than expected (Windows)**
On Windows, connections to closed ports on `localhost` can take about 1 second
each to fail instead of 0.3 seconds. Use more threads (`--threads 100`).

**I know a port is open but the scanner doesn't show it**
- The host may be slow. Increase `CONNECT_TIMEOUT` (see [section 16](#16-changing-the-settings)).
- A firewall may be blocking you.
- The service may only listen on a different address (e.g. only on `127.0.0.1`,
  not on the network).
- The port number may be above the number you entered.

**Every port times out on a remote host**
The host may be offline, or a firewall may be silently dropping all your
connections. Check that you can reach it in another way first.

**The banner looks like garbage characters**
Some services (databases, for example) send binary data rather than text. The
scanner drops unreadable bytes, so you see only fragments. The port is still open.

**My antivirus or firewall complained**
Port scans look like attack reconnaissance, because that's what they are.
Security software may warn about them, especially scans of other machines.
Another reason to stick to targets you're authorized to scan.

---

## 19. How it works under the hood

The scanner performs a **TCP connect scan**: for each port, it asks the operating
system to open a normal TCP connection, the same as a web browser or SSH client
would.

```
For each target:
    resolve the hostname to an IP address
    For each port from 1 to N:
        try to connect (wait up to 0.3 s)
            connected?  → port is OPEN
                          wait up to 1 s for a banner, print the result
            refused or timed out? → not open, print nothing
        close the connection
    print a sorted summary
```

The code is split into small functions:

| Function | Job |
|---|---|
| `main()` | Reads options or prompts, validates them, scans each target |
| `get_args()` | Defines and reads the `-t`, `-p` and `--threads` options |
| `parse_targets(text)` | Splits the target text on commas and trims spaces |
| `parse_port_count(text)` | Turns the port count into a number and checks the range |
| `scan(target, ports, threads)` | Resolves the target, prints the header, runs every port check, prints the summary |
| `scan_port(ip, port)` | Tries one connection. Returns `(port, banner)` if open, `None` otherwise |
| `get_banner(sock)` | Reads up to 1024 bytes and decodes them safely |
| `report(port, banner)` | Prints one open port in green |

Every line of `port_scanner.py` is commented, so reading the file from top to
bottom is the best way to learn how each piece works.

**Connect scan vs. other scan types:** tools like Nmap can also do "SYN"
(half-open) scans that need admin rights and raw packets. This tool deliberately
doesn't: a connect scan is simpler, needs no special permissions, and is easy for
the target to see and log, which is appropriate for learning.

---

## 20. Limitations

- **TCP only.** UDP services (DNS on 53/UDP, SNMP on 161/UDP) aren't detected.
- **Ports always start at 1.** No custom ranges (`20-25`) or lists (`22,80,443`).
- **IPv4 only.** IPv6 addresses aren't supported.
- **No IP ranges or CIDR** (`192.168.1.0/24`). List each target.
- **Banners only from services that speak first.** Web servers show no banner.
- **Only the first line of a banner** is printed.
- **No saved output.** Results print to the screen only (see below for a workaround).
- **"Not open" isn't split into closed vs. filtered.** Both are simply not printed.

**Saving results to a file:** use your shell's redirection:

```bash
python port_scanner.py -t 127.0.0.1 -p 1000 --threads 50 > results.txt
```

Colours are turned off automatically when output goes to a file, so the file
contains plain text. Always give `-t` and `-p` when saving to a file, because
the prompts would go into the file and you wouldn't see them.

---

## 21. FAQ

**Is this the same as Nmap?**
No. Nmap is a professional tool with many scan types, service detection and
scripting. This is a learning project that does the core idea (find open ports,
read banners) in about 200 lines of readable Python.

**Is it legal to use?**
Using it on systems you own or are authorized to test is fine. Using it on
other people's systems without permission may not be. See [section 1](#1-before-you-start-the-rules).

**Do I need to run it as administrator?**
No. Connect scans use normal connections.

**Why does it say port 135 and 445 are open on my Windows PC?**
Those are standard Windows services (RPC and file sharing). It's normal.

**Can the target tell I'm scanning it?**
Yes. Every check is a full connection, which servers and firewalls can log.

**Why does a port show as open but with no banner?**
The service is waiting for you to send something first. That's normal for web
servers and many others. See [section 12](#12-banners-what-they-are-and-what-they-tell-you).

---

## 22. Cheat sheet

```bash
# Show help
python port_scanner.py --help

# Interactive mode
python port_scanner.py

# One target, first 100 ports
python port_scanner.py -t 127.0.0.1 -p 100

# Fast scan of well-known ports
python port_scanner.py -t 127.0.0.1 -p 1024 --threads 100

# Several targets
python port_scanner.py -t "127.0.0.1, scanme.nmap.org" -p 100 --threads 20

# Every port on your own machine
python port_scanner.py -t 127.0.0.1 -p 65535 --threads 100

# Save results to a file
python port_scanner.py -t 127.0.0.1 -p 1000 --threads 50 > results.txt
```
