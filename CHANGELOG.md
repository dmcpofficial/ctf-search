# Changelog

All notable changes to **CTF Search** are documented here.

## [1.1.0] - 2026-12-30
### Added
- 7 educational CTF reference notes (`Encoding_and_Crypto_Basics`, `Forensics_and_PCAP`, `Web_Inspection_Checklist`, `Binary_and_ELF_Analysis`, `Networking_and_DNS_Basics`, `Archive_and_File_Recovery`, `CTF_Workflow_Checklist`).
- Custom SVG repository banner, `CHANGELOG.md`, `CONTRIBUTING.md`, and `SECURITY.md`.

## [1.0.0] - 2026-12-30
### Added
- Shared storage & regex search engine (`core.py`).
- Unified Desktop GUI + Terminal CLI (`main.py`) and zero-dependency local REST API (`web_server.py`).
- XSS-safe Dark/Light Web UI (`index.html`) with live disk sync and standalone fallback.
- Automated `unittest` suite (`tests/test_core.py`) and Python 3.10–3.12 GitHub Actions CI.
