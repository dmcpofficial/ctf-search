"""Automated unit & integration tests for CTF Search core and web API."""

from __future__ import annotations

import json
import tempfile
import threading
import unittest
from pathlib import Path
from urllib.error import HTTPError
from urllib.request import Request, urlopen

from core import (
    InvalidNoteTitleError,
    NoteExistsError,
    NoteNotFoundError,
    NoteStoreError,
    NotesStore,
    sanitize_title,
)
from main import main as cli_main
from web_server import create_server


class TestNotesStore(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        root = Path(self._tmp.name)
        self.notes_dir = root / "notes"
        self.recent_file = root / "recent.json"
        self.store = NotesStore(notes_dir=self.notes_dir, recent_file=self.recent_file, max_recent=3)

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def test_sanitize_title_validation(self) -> None:
        self.assertEqual(sanitize_title("  nmap_scan.txt "), "nmap_scan")
        self.assertEqual(sanitize_title("SQLi / Payloads"), "SQLi _ Payloads")
        with self.assertRaises(InvalidNoteTitleError):
            sanitize_title("   ")
        with self.assertRaises(InvalidNoteTitleError):
            sanitize_title("../secret")

    def test_crud_and_recent_history(self) -> None:
        created = self.store.create_note("nmap", "sudo nmap -sS -sV <ip>")
        self.assertEqual(created, "nmap")
        self.assertEqual(self.store.get_note("nmap"), "sudo nmap -sS -sV <ip>")

        with self.assertRaises(NoteExistsError):
            self.store.create_note("nmap", "duplicate")

        self.store.record_recent("nmap")
        self.assertEqual(self.store.get_recent_notes(), ["nmap"])

        renamed = self.store.update_note("nmap", "nmap_cheatsheet", "nmap -sC -sV <ip>")
        self.assertEqual(renamed, "nmap_cheatsheet")
        self.assertFalse(self.store.exists("nmap"))
        self.assertEqual(self.store.get_recent_notes(), ["nmap_cheatsheet"])

        self.store.delete_note("nmap_cheatsheet")
        self.assertFalse(self.store.exists("nmap_cheatsheet"))
        self.assertEqual(self.store.get_recent_notes(), [])

        with self.assertRaises(NoteNotFoundError):
            self.store.get_note("nonexistent")

    def test_search_ranking_and_regex(self) -> None:
        self.store.create_note("Hydra", "hydra -l root -P rockyou.txt ssh://10.0.0.1")
        self.store.create_note("SSH", "ssh -i id_rsa user@10.0.0.1\nhydra fallback")

        results = self.store.search("hydra")
        self.assertEqual([r.title for r in results], ["Hydra", "SSH"])
        self.assertEqual(results[0].match_count, 2)  # 1 in title + 1 in content

        regex_results = self.store.search(r"10\.0\.0\.\d+", use_regex=True)
        self.assertEqual(len(regex_results), 2)

        with self.assertRaises(NoteStoreError):
            self.store.search("[unclosed", use_regex=True)


class TestWebAPIAndCLI(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        root = Path(self._tmp.name)
        self.store = NotesStore(notes_dir=root / "notes", recent_file=root / "recent.json")
        self.store.create_note("LinPEAS", "find / -perm -u=s -type f 2>/dev/null")

        self.server = create_server(host="127.0.0.1", port=0, store=self.store)
        self.port = self.server.server_address[1]
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        self.thread.start()

    def tearDown(self) -> None:
        self.server.shutdown()
        self.server.server_close()
        self.thread.join(timeout=2)
        self._tmp.cleanup()

    def _request_json(self, method: str, path: str, payload: dict | None = None) -> tuple[int, dict]:
        data = json.dumps(payload).encode("utf-8") if payload is not None else None
        headers = {"Content-Type": "application/json"} if data is not None else {}
        req = Request(f"http://127.0.0.1:{self.port}{path}", data=data, headers=headers, method=method)
        try:
            with urlopen(req, timeout=5) as resp:
                return resp.status, json.loads(resp.read().decode("utf-8"))
        except HTTPError as err:
            return err.code, json.loads(err.read().decode("utf-8"))

    def test_rest_api_lifecycle(self) -> None:
        status, data = self._request_json("GET", "/api/notes")
        self.assertEqual(status, 200)
        self.assertEqual(data["count"], 1)
        self.assertIn("LinPEAS", data["notes"])

        status, created = self._request_json(
            "POST", "/api/notes", {"title": "Gobuster", "content": "gobuster dir -u http://target -w common.txt"}
        )
        self.assertEqual(status, 201)
        self.assertEqual(created["title"], "Gobuster")

        status, dup = self._request_json("POST", "/api/notes", {"title": "Gobuster", "content": "dup"})
        self.assertEqual(status, 409)
        self.assertIn("error", dup)

        status, search = self._request_json("GET", "/api/search?q=gobuster")
        self.assertEqual(status, 200)
        self.assertEqual(len(search["results"]), 1)

        status, updated = self._request_json(
            "PUT", "/api/notes/Gobuster", {"title": "Gobuster_Dir", "content": "gobuster dir -u http://10.10.10.10"}
        )
        self.assertEqual(status, 200)
        self.assertEqual(updated["title"], "Gobuster_Dir")

        status, deleted = self._request_json("DELETE", "/api/notes/Gobuster_Dir")
        self.assertEqual(status, 200)
        self.assertEqual(deleted["deleted"], "Gobuster_Dir")

    def test_cli_flags(self) -> None:
        notes_arg = ["--notes-dir", str(self.store.notes_dir)]
        self.assertEqual(cli_main([*notes_arg, "--list"]), 0)
        self.assertEqual(cli_main([*notes_arg, "--search", "perm"]), 0)
        self.assertEqual(cli_main([*notes_arg, "--show", "LinPEAS"]), 0)
        self.assertEqual(cli_main([*notes_arg, "--search", "definitely_not_found"]), 1)


if __name__ == "__main__":
    unittest.main()
