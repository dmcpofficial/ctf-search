# Security Policy

## Local-First Design
- `web_server.py` binds exclusively to `127.0.0.1` by default so your local `notes/` directory is not exposed to your LAN.
- `core.py` enforces strict single-segment filename sanitization (`sanitize_title`) to prevent path traversal.
- `index.html` escapes all note text before rendering search highlights to prevent XSS when viewing payloads.

## Reporting Issues
Please report security bugs privately to [@dmcpofficial](https://github.com/dmcpofficial).
