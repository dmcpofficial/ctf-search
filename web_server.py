"""Zero-dependency local HTTP server & JSON API for CTF Notes Manager."""

from __future__ import annotations

import json
import webbrowser
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any
from urllib.parse import parse_qs, unquote, urlparse

from core import (
    BASE_DIR,
    InvalidNoteTitleError,
    NoteExistsError,
    NoteNotFoundError,
    NoteStoreError,
    NotesStore,
)


def make_handler(store: NotesStore, index_path: Path) -> type[BaseHTTPRequestHandler]:
    """Create a request handler class bound to a specific NotesStore instance."""

    class CTFWebHandler(BaseHTTPRequestHandler):
        def log_message(self, format: str, *args: Any) -> None:  # noqa: A002
            # Keep server stdout concise
            return

        def _send_json(self, payload: Any, status: int = HTTPStatus.OK) -> None:
            body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
            self.send_response(status)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(body)

        def _send_html(self, path: Path) -> None:
            if not path.is_file():
                self._send_json({"error": "index.html not found"}, HTTPStatus.NOT_FOUND)
                return
            body = path.read_bytes()
            self.send_response(HTTPStatus.OK)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def _read_json_body(self) -> dict[str, Any]:
            length = int(self.headers.get("Content-Length", "0"))
            if length <= 0 or length > 2 * 1024 * 1024:
                raise ValueError("Invalid or missing request payload.")
            raw = self.rfile.read(length)
            data = json.loads(raw.decode("utf-8"))
            if not isinstance(data, dict):
                raise ValueError("Expected JSON object.")
            return data

        def do_GET(self) -> None:  # noqa: N802
            parsed = urlparse(self.path)
            path = parsed.path

            if path in ("/", "/index.html"):
                self._send_html(index_path)
                return

            if path == "/api/notes":
                notes = store.get_all_notes()
                recent = store.get_recent_notes()
                self._send_json({"notes": notes, "recent": recent, "count": len(notes)})
                return

            if path.startswith("/api/notes/"):
                title = unquote(path[len("/api/notes/") :])
                try:
                    content = store.get_note(title)
                    recent = store.record_recent(title)
                    self._send_json({"title": title, "content": content, "recent": recent})
                except NoteNotFoundError as exc:
                    self._send_json({"error": str(exc)}, HTTPStatus.NOT_FOUND)
                return

            if path == "/api/search":
                qs = parse_qs(parsed.query)
                query = (qs.get("q") or [""])[0]
                use_regex = (qs.get("regex") or ["0"])[0] in ("1", "true", "yes")
                try:
                    matches = store.search(query, use_regex=use_regex)
                    self._send_json(
                        {
                            "query": query,
                            "regex": use_regex,
                            "results": [
                                {
                                    "title": m.title,
                                    "content": m.content,
                                    "match_count": m.match_count,
                                    "matching_lines": m.matching_lines,
                                }
                                for m in matches
                            ],
                        }
                    )
                except NoteStoreError as exc:
                    self._send_json({"error": str(exc)}, HTTPStatus.BAD_REQUEST)
                return

            self._send_json({"error": "Not found"}, HTTPStatus.NOT_FOUND)

        def do_POST(self) -> None:  # noqa: N802
            parsed = urlparse(self.path)
            if parsed.path != "/api/notes":
                self._send_json({"error": "Not found"}, HTTPStatus.NOT_FOUND)
                return

            try:
                body = self._read_json_body()
                title = str(body.get("title", ""))
                content = str(body.get("content", ""))
                created_title = store.create_note(title, content)
                recent = store.record_recent(created_title)
                self._send_json(
                    {"title": created_title, "content": content, "recent": recent},
                    HTTPStatus.CREATED,
                )
            except (ValueError, InvalidNoteTitleError) as exc:
                self._send_json({"error": str(exc)}, HTTPStatus.BAD_REQUEST)
            except NoteExistsError as exc:
                self._send_json({"error": str(exc)}, HTTPStatus.CONFLICT)

        def do_PUT(self) -> None:  # noqa: N802
            parsed = urlparse(self.path)
            if not parsed.path.startswith("/api/notes/"):
                self._send_json({"error": "Not found"}, HTTPStatus.NOT_FOUND)
                return

            old_title = unquote(parsed.path[len("/api/notes/") :])
            try:
                body = self._read_json_body()
                new_title = str(body.get("title", old_title))
                content = str(body.get("content", ""))
                updated_title = store.update_note(old_title, new_title, content)
                recent = store.record_recent(updated_title)
                self._send_json({"title": updated_title, "content": content, "recent": recent})
            except (ValueError, InvalidNoteTitleError) as exc:
                self._send_json({"error": str(exc)}, HTTPStatus.BAD_REQUEST)
            except NoteNotFoundError as exc:
                self._send_json({"error": str(exc)}, HTTPStatus.NOT_FOUND)
            except NoteExistsError as exc:
                self._send_json({"error": str(exc)}, HTTPStatus.CONFLICT)

        def do_DELETE(self) -> None:  # noqa: N802
            parsed = urlparse(self.path)
            if not parsed.path.startswith("/api/notes/"):
                self._send_json({"error": "Not found"}, HTTPStatus.NOT_FOUND)
                return

            title = unquote(parsed.path[len("/api/notes/") :])
            try:
                store.delete_note(title)
                recent = store.get_recent_notes()
                self._send_json({"deleted": title, "recent": recent})
            except NoteNotFoundError as exc:
                self._send_json({"error": str(exc)}, HTTPStatus.NOT_FOUND)

    return CTFWebHandler


def create_server(
    host: str = "127.0.0.1",
    port: int = 8080,
    store: NotesStore | None = None,
    index_path: Path | None = None,
) -> ThreadingHTTPServer:
    """Instantiate a configured ThreadingHTTPServer without starting its loop."""
    active_store = store or NotesStore()
    active_index = index_path or (BASE_DIR / "index.html")
    handler_cls = make_handler(active_store, active_index)
    return ThreadingHTTPServer((host, port), handler_cls)


def run_web_server(
    host: str = "127.0.0.1",
    port: int = 8080,
    open_browser: bool = True,
    store: NotesStore | None = None,
) -> None:
    """Start the local web UI server and serve until interrupted."""
    server = create_server(host=host, port=port, store=store)
    actual_port = server.server_address[1]
    url = f"http://{host}:{actual_port}"
    print(f"CTF Search Web UI running at {url}")
    print(f"Serving notes from: {(store or NotesStore()).notes_dir}")
    print("Press Ctrl+C to stop.")

    if open_browser:
        webbrowser.open(url)

    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nShutting down web server.")
    finally:
        server.server_close()


if __name__ == "__main__":
    run_web_server()
