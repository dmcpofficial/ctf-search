<div align="center">

# CTF Search

### Fast, Zero-Dependency Cheat Sheet & Notes Manager for Capture The Flag

[![Python CI](https://img.shields.io/github/actions/workflow/status/dmcpofficial/ctf-search/ci.yml?branch=main&style=for-the-badge&logo=githubactions&logoColor=white&label=Python%20CI)](https://github.com/dmcpofficial/ctf-search/actions/workflows/ci.yml)
[![Python 3.10+](https://img.shields.io/badge/Python-3.10%2B-3776AB?style=for-the-badge&logo=python&logoColor=white)](https://www.python.org/)
[![Dependencies](https://img.shields.io/badge/Dependencies-Zero-10B981?style=for-the-badge)](core.py)
[![License: MIT](https://img.shields.io/badge/License-MIT-F59E0B?style=for-the-badge)](LICENSE)

<p align="center">
  <strong>One shared <code>notes/</code> knowledge base — accessible via Desktop GUI, Local Web UI, or Terminal CLI.</strong>
</p>

[Features](#-features) •
[Quick Start](#-quick-start) •
[Usage Modes](#-usage-modes) •
[Architecture](#-architecture) •
[REST API](#-local-rest-api) •
[Included Cheat Sheets](#-included-ctf-cheat-sheets)

</div>

---

## ✨ Features

| Capability | Details |
| :--- | :--- |
| 🖥️ **Desktop GUI (Tkinter)** | Sleek Dark Cyber & Light themes, live substring + regex search with highlighting, multi-line modal note editor, one-click clipboard copy, and keyboard shortcuts. |
| 🌐 **Web UI + Live Disk Sync** | Built-in `http.server` API syncing directly with your local `notes/` folder — plus an automatic **offline `localStorage` fallback** with JSON Import/Export if opened standalone. |
| ⌨️ **Terminal CLI Search** | Instant `grep`-style search across all cheat sheets right inside your terminal with ranked results, line numbers, and ANSI match highlighting. |
| 🔎 **Smart Ranked Search** | Supports case-insensitive text & **Regular Expressions**, ranking title hits first, then match frequency, with exact hit counts per note. |
| 🛡️ **Safe by Design** | Strict path-traversal protection on note titles, XSS-safe HTML escaping in the web UI (so `<target-ip>` and `<script>` CTF payloads render literally), and localhost-only default binding. |
| 📦 **Zero External Dependencies** | Runs out of the box with the Python 3 standard library — no `pip install`, no database, no build step. |

---

## 🚀 Quick Start

```bash
# 1. Clone the repository
git clone https://github.com/dmcpofficial/ctf-search.git
cd ctf-search

# 2. Launch the Desktop GUI (default)
python main.py
```

> **Tip:** Prefer the browser or staying in the terminal? Run `python main.py --web` or `python main.py --search nmap` — all three modes share the exact same `notes/` folder.

---

## 🎯 Usage Modes

### 1. Desktop GUI

```bash
python main.py
```

| Shortcut | Action |
| :--- | :--- |
| `Ctrl + F` | Focus search bar |
| `Ctrl + N` | Create a new note |
| `Ctrl + E` | Edit the selected note |
| `Ctrl + S` | Save inside the note editor modal |
| `F5` | Reload notes from disk |

### 2. Local Web App (Live `notes/` Sync)

```bash
python main.py --web
# Custom port or headless launch:
python main.py --web --port 9000 --no-browser
```

Press `/` anywhere in the web UI to jump straight to search, or open `index.html` directly in a browser for standalone offline mode with JSON backup Import/Export.

### 3. Terminal CLI (Fast Shell Lookup)

```bash
# List all available notes
python main.py --list

# Search across all notes (case-insensitive)
python main.py --search hydra

# Regex search across all notes
python main.py --search "10\.\d+\.\d+\.\d+" --regex

# Print a specific cheat sheet to stdout
python main.py --show Linux_Previleage_Escalation
```

---

## 🏗️ Architecture

```mermaid
flowchart LR
    Notes[("notes/*.txt & *.md<br/>+ ctf_recent_notes.json")]
    Core["core.py<br/>NotesStore & Search Engine"]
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

```text
ctf-search/
├── main.py                    # Unified entrypoint (Desktop GUI + CLI + --web launcher)
├── core.py                    # Filesystem NotesStore, path sanitization & regex search engine
├── web_server.py              # Zero-dependency ThreadingHTTPServer & JSON REST API
├── index.html                 # Modern Dark/Light Web UI (live API + standalone fallback)
├── ui.py                      # Backwards-compatible GUI launcher shim
├── notes/                     # Plain-text CTF cheat sheets (.txt / .md)
├── tests/
│   └── test_core.py           # Unit, REST API, and CLI integration tests
└── .github/workflows/ci.yml   # Automated test suite on Python 3.10–3.12
```

---

## 🔌 Local REST API

When running `python main.py --web`, the local server exposes a clean JSON API bound to `127.0.0.1`:

| Method | Endpoint | Description |
| :--- | :--- | :--- |
| `GET` | `/api/notes` | List all notes, total count, and recent history |
| `POST` | `/api/notes` | Create a new note (`{"title", "content"}`) |
| `GET` | `/api/notes/<title>` | Read a single note and record it in recent history |
| `PUT` | `/api/notes/<title>` | Update content or rename an existing note |
| `DELETE` | `/api/notes/<title>` | Delete a note and prune it from recent history |
| `GET` | `/api/search?q=<query>&regex=0\|1` | Ranked search with hit counts and matching line numbers |

---

## 📚 Included CTF Cheat Sheets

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

## 🧪 Running Tests

```bash
python -m unittest discover -s tests -v
```

---

## 📄 License

Distributed under the **MIT License**. See [LICENSE](LICENSE) for details.

> *Disclaimer: The bundled security cheat sheets are intended strictly for Capture The Flag (CTF) competitions, authorized penetration testing, and educational lab environments.*
