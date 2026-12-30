<div align="center">

<img src="docs/images/banner.svg" alt="CTF Search Banner" width="100%" />

<br/><br/>

[![CI](https://github.com/dmcpofficial/ctf-search/actions/workflows/ci.yml/badge.svg)](https://github.com/dmcpofficial/ctf-search/actions/workflows/ci.yml)
![Release](https://img.shields.io/badge/Release-v1.1.0-10B981?style=flat-square)
[![Author](https://img.shields.io/badge/Created_by-Pasindu_Dissanayaka_(@dmcpofficial)-18181B?style=flat-square&logo=github&logoColor=white)](https://github.com/dmcpofficial)
![License](https://img.shields.io/badge/License-MIT-10B981?style=flat-square)
![Python](https://img.shields.io/badge/Python-3.10+-3776AB?style=flat-square&logo=python&logoColor=white)
![Dependencies](https://img.shields.io/badge/Dependencies-Zero_External-059669?style=flat-square)
![Notes](https://img.shields.io/badge/Cheat_Sheets-25_Included-38BDF8?style=flat-square)

<p>
  <strong>Fast, zero-dependency Capture The Flag cheat sheet &amp; notes manager</strong> sharing one plain-text <code>notes/</code> knowledge base across a <strong>Dark/Light Desktop GUI</strong>, a <strong>Local Web App with live disk sync</strong>, and an instant <strong>Terminal CLI search</strong>.
</p>

<p>
  <a href="#system-architecture">Architecture</a> &bull;
  <a href="#key-features">Features</a> &bull;
  <a href="#quick-start-installation">Quick Start</a> &bull;
  <a href="#usage-modes">Usage Modes</a> &bull;
  <a href="#local-rest-api">REST API</a> &bull;
  <a href="CHANGELOG.md">Changelog</a> &bull;
  <a href="CONTRIBUTING.md">Contributing</a>
</p>

</div>

---

## Table of Contents

1. [System Architecture](#system-architecture)
2. [Key Features](#key-features)
3. [Quick Start Installation](#quick-start-installation)
4. [Usage Modes](#usage-modes)
5. [Local REST API](#local-rest-api)
6. [Included CTF Cheat Sheets](#included-ctf-cheat-sheets)
7. [Project Structure](#project-structure)
8. [About Me & Credits](#about-me--credits)

---

## System Architecture

```mermaid
flowchart LR
    Notes[("notes/*.txt & *.md<br/>+ ctf_recent_notes.json")]
    Core["core.py<br/>NotesStore &amp; Regex Search Engine"]
    GUI["main.py (Desktop GUI)<br/>Tkinter Dark/Light App"]
    CLI["main.py (CLI Mode)<br/>--search / --list / --show"]
    API["web_server.py<br/>Local HTTP JSON API"]
    Web["index.html<br/>XSS-Safe Web UI"]

    Notes <--> Core
    Core <--> GUI
    Core <--> CLI
    Core <--> API
    API <--> Web
```

---

## Key Features

| Mode / Capability | Highlights |
| :--- | :--- |
| **Desktop GUI (`python main.py`)** | Dark Cyber & Light themes, live substring + Regex search with match highlights, multi-line modal Add/Edit dialog (`Ctrl+S`), one-click Copy, and keyboard shortcuts. |
| **Local Web App (`python main.py --web`)** | Zero-dependency `ThreadingHTTPServer` syncing directly with `notes/`, plus automatic **offline `localStorage` fallback** with JSON Import/Export if opened standalone. |
| **Terminal CLI (`python main.py --search`)** | Instant `grep`-style lookup across all 25 notes with ranked title-first results, hit counts, line numbers, and ANSI match highlighting. |
| **Security & Reliability** | Strict path-traversal sanitization (`sanitize_title`), XSS-safe HTML escaping in `index.html` (renders `<target-ip>` & `<script>` literally), localhost-only default binding, and automated `unittest` CI. |

---

## Quick Start Installation

```bash
# 1. Clone the repository
git clone https://github.com/dmcpofficial/ctf-search.git
cd ctf-search

# 2. Launch Desktop GUI (no pip install needed!)
python main.py

# Or launch the Local Web UI
python main.py --web

# Or run tests
python -m unittest discover -s tests -v
```

---

## Usage Modes

### Desktop Shortcuts
| Shortcut | Action |
| :--- | :--- |
| `Ctrl + F` | Focus search bar |
| `Ctrl + N` | Create a new note |
| `Ctrl + E` | Edit selected note |
| `Ctrl + S` | Save inside editor modal |
| `F5` | Reload notes from disk |

### CLI Commands
```bash
python main.py --list                                 # List all 25 notes
python main.py --search tshark                        # Case-insensitive search
python main.py --search "10\.\d+\.\d+\.\d+" --regex   # Regex search
python main.py --show Forensics_and_PCAP              # Print full note to stdout
python main.py --web --port 9000 --no-browser         # Custom web server port
```

---

## Local REST API

| Method | Endpoint | Description |
| :--- | :--- | :--- |
| `GET` | `/api/notes` | List all notes, total count, and recent history |
| `POST` | `/api/notes` | Create a new note (`{"title", "content"}`) |
| `GET` | `/api/notes/<title>` | Read a note and update recent history |
| `PUT` | `/api/notes/<title>` | Update content or rename an existing note |
| `DELETE` | `/api/notes/<title>` | Delete a note and prune recent history |
| `GET` | `/api/search?q=<query>&regex=0\|1` | Ranked search with hit counts & matching line numbers |

---

## Included CTF Cheat Sheets

<details>
<summary><strong>View all 25 bundled cheat sheets in <code>notes/</code></strong></summary>

- **Methodology & Recon:** `CTF_Workflow_Checklist`, `CTF`, `Networking_and_DNS_Basics`, `nmap`, `path to hack`, `wordpress_scan`, `Running Process cat etc`
- **Web Inspection:** `Web_Inspection_Checklist`
- **Crypto & Encoding:** `Encoding_and_Crypto_Basics`, `PGP_ASC_Details`, `RSA Decryption`
- **Forensics, PCAP & Archives:** `Forensics_and_PCAP`, `Archive_and_File_Recovery`, `ImageMeta`, `image_steghide_extract`, `ZipCrack`
- **Reverse Engineering & Binary Analysis:** `Binary_and_ELF_Analysis`, `Reverse_ENG_FILE`
- **System & Credentials Reference:** `Linux_Previleage_Escalation`, `escalation`, `Hydra_Brutforce`, `HYDRA_LOGIN_BRUTEFORCE`, `HYDRA_SSH_Brutforce`, `John`, `SSH`

</details>

---

## Project Structure

```text
ctf-search/
├── main.py                    # Unified Desktop GUI, CLI & --web launcher
├── core.py                    # Filesystem NotesStore, path sanitization & regex search
├── web_server.py              # Zero-dependency ThreadingHTTPServer & JSON API
├── index.html                 # Dark/Light XSS-safe Web UI (API + offline fallback)
├── ui.py                      # Backwards-compatible GUI launcher shim
├── notes/                     # 25 plain-text CTF reference notes
├── tests/test_core.py         # Unit, REST API & CLI test suite
└── .github/workflows/ci.yml   # Automated Python 3.10–3.12 CI
```

---

## About Me & Credits

> **Pasindu Dissanayaka** ([`@dmcpofficial`](https://github.com/dmcpofficial)) — Creator & Developer of **CTF Search**.

| Role | Creator | Profile |
| :--- | :--- | :--- |
| **Creator & Developer** | **Pasindu Dissanayaka** | [![GitHub](https://img.shields.io/badge/GitHub-@dmcpofficial-18181B?style=flat-square&logo=github&logoColor=white)](https://github.com/dmcpofficial) |

---

## License

Released under the [MIT License](LICENSE) &copy; 2026 **Pasindu Dissanayaka (`@dmcpofficial`)**. See [SECURITY.md](SECURITY.md) and [CONTRIBUTING.md](CONTRIBUTING.md).

> *Disclaimer: Bundled security reference notes are intended strictly for Capture The Flag (CTF) competitions, authorized testing, and educational labs.*

<div align="center">
Designed &amp; built with care by <a href="https://github.com/dmcpofficial"><strong>Pasindu Dissanayaka (@dmcpofficial)</strong></a> &bull; Fast, local-first CTF knowledge base.
</div>
