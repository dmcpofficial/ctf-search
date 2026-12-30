"""Core storage, search, and history engine for CTF Notes Manager."""

from __future__ import annotations

import json
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, List, Optional

BASE_DIR = Path(__file__).resolve().parent
DEFAULT_NOTES_DIR = BASE_DIR / "notes"
DEFAULT_RECENT_FILE = BASE_DIR / "ctf_recent_notes.json"
SUPPORTED_EXTENSIONS = (".txt", ".md")


@dataclass(frozen=True)
class SearchMatch:
    """Represents a matching note from a search query."""

    title: str
    content: str
    match_count: int
    matching_lines: List[tuple[int, str]]


class NoteStoreError(Exception):
    """Base error for note store operations."""


class NoteExistsError(NoteStoreError):
    """Raised when creating or renaming to a title that already exists."""


class NoteNotFoundError(NoteStoreError):
    """Raised when a requested note does not exist."""


class InvalidNoteTitleError(NoteStoreError):
    """Raised when a note title is empty or unsafe."""


def sanitize_title(title: str) -> str:
    """Sanitize a note title into a safe single-segment filename stem."""
    cleaned = title.strip()
    if not cleaned:
        raise InvalidNoteTitleError("Note title cannot be empty.")
    if ".." in cleaned:
        raise InvalidNoteTitleError("Note title contains invalid path characters.")

    # Replace disallowed filesystem characters while preserving readability
    safe = "".join(c if (c.isalnum() or c in (" ", "-", "_", ".")) else "_" for c in cleaned)
    safe = safe.strip(" .")
    if not safe:
        raise InvalidNoteTitleError("Note title cannot be empty.")

    # Strip trailing .txt/.md if the user typed an extension manually
    for ext in SUPPORTED_EXTENSIONS:
        if safe.lower().endswith(ext):
            safe = safe[: -len(ext)].strip(" .")
    if not safe:
        raise InvalidNoteTitleError("Note title cannot be empty.")

    return safe


class NotesStore:
    """Filesystem-backed store for CTF notes and recent-note history."""

    def __init__(
        self,
        notes_dir: Path | str = DEFAULT_NOTES_DIR,
        recent_file: Path | str = DEFAULT_RECENT_FILE,
        max_recent: int = 8,
    ) -> None:
        self.notes_dir = Path(notes_dir).resolve()
        self.recent_file = Path(recent_file).resolve()
        self.max_recent = max_recent
        self.notes_dir.mkdir(parents=True, exist_ok=True)

    def _resolve_note_path(self, title: str, extension: str = ".txt") -> Path:
        safe = sanitize_title(title)
        candidate = (self.notes_dir / f"{safe}{extension}").resolve()
        if candidate.parent != self.notes_dir:
            raise InvalidNoteTitleError("Unsafe note path detected.")
        return candidate

    def _find_existing_path(self, title: str) -> Optional[Path]:
        """Find an existing file matching the given title (.txt, .md, or exact)."""
        if not title or "/" in title or "\\" in title or ".." in title:
            return None

        for ext in SUPPORTED_EXTENSIONS:
            candidate = (self.notes_dir / f"{title}{ext}").resolve()
            if candidate.parent == self.notes_dir and candidate.is_file():
                return candidate

        try:
            safe = sanitize_title(title)
        except InvalidNoteTitleError:
            return None

        for ext in SUPPORTED_EXTENSIONS:
            candidate = (self.notes_dir / f"{safe}{ext}").resolve()
            if candidate.parent == self.notes_dir and candidate.is_file():
                return candidate
        return None

    def list_titles(self) -> List[str]:
        """Return sorted list of all available note titles."""
        titles: Dict[str, Path] = {}
        for entry in self.notes_dir.iterdir():
            if not entry.is_file():
                continue
            if entry.suffix.lower() in SUPPORTED_EXTENSIONS:
                titles[entry.stem] = entry
            elif entry.suffix == "" and not entry.name.startswith("."):
                titles[entry.name] = entry
        return sorted(titles.keys(), key=str.casefold)

    def get_all_notes(self) -> Dict[str, str]:
        """Return a mapping of {title: content} for all notes."""
        return {title: self.get_note(title) for title in self.list_titles()}

    def exists(self, title: str) -> bool:
        return self._find_existing_path(title) is not None

    def get_note(self, title: str) -> str:
        """Read and return a note's text content."""
        path = self._find_existing_path(title)
        if path is None:
            # Fallback for extensionless legacy notes
            raw_candidate = (self.notes_dir / title).resolve()
            if raw_candidate.parent == self.notes_dir and raw_candidate.is_file():
                path = raw_candidate
            else:
                raise NoteNotFoundError(f"Note '{title}' not found.")

        return path.read_text(encoding="utf-8", errors="replace")

    def create_note(self, title: str, content: str) -> str:
        """Create a new note and return its normalized title."""
        safe_title = sanitize_title(title)
        if self.exists(safe_title):
            raise NoteExistsError(f"A note titled '{safe_title}' already exists.")

        path = self._resolve_note_path(safe_title)
        path.write_text(content, encoding="utf-8")
        return safe_title

    def update_note(self, old_title: str, new_title: str, content: str) -> str:
        """Update an existing note's content and optionally rename it."""
        old_path = self._find_existing_path(old_title)
        if old_path is None:
            raise NoteNotFoundError(f"Note '{old_title}' not found.")

        safe_new = sanitize_title(new_title)
        if safe_new != old_path.stem:
            if self.exists(safe_new):
                raise NoteExistsError(f"A note titled '{safe_new}' already exists.")
            new_path = self._resolve_note_path(safe_new, extension=old_path.suffix or ".txt")
            old_path.rename(new_path)
            self._rename_recent(old_path.stem, safe_new)
            target_path = new_path
        else:
            target_path = old_path

        target_path.write_text(content, encoding="utf-8")
        return target_path.stem

    def delete_note(self, title: str) -> None:
        """Delete a note from disk and prune it from recent history."""
        path = self._find_existing_path(title)
        if path is None:
            raise NoteNotFoundError(f"Note '{title}' not found.")
        stem = path.stem
        path.unlink()
        recent = [item for item in self.get_recent_notes() if item != stem]
        self._save_recent_notes(recent)

    def get_recent_notes(self) -> List[str]:
        """Load recent notes and prune entries that no longer exist on disk."""
        if not self.recent_file.is_file():
            return []
        try:
            raw = json.loads(self.recent_file.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            return []
        if not isinstance(raw, list):
            return []

        valid_titles = set(self.list_titles())
        cleaned: List[str] = []
        for item in raw:
            if isinstance(item, str) and item in valid_titles and item not in cleaned:
                cleaned.append(item)
        return cleaned[: self.max_recent]

    def record_recent(self, title: str) -> List[str]:
        """Move a note title to the front of recent history and persist."""
        if not self.exists(title):
            return self.get_recent_notes()
        recent = [item for item in self.get_recent_notes() if item != title]
        recent.insert(0, title)
        recent = recent[: self.max_recent]
        self._save_recent_notes(recent)
        return recent

    def _rename_recent(self, old_title: str, new_title: str) -> None:
        if not self.recent_file.is_file():
            return
        try:
            raw = json.loads(self.recent_file.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            return
        if not isinstance(raw, list):
            return
        valid_titles = set(self.list_titles())
        updated: List[str] = []
        for item in raw:
            if not isinstance(item, str):
                continue
            mapped = new_title if item == old_title else item
            if mapped in valid_titles and mapped not in updated:
                updated.append(mapped)
        self._save_recent_notes(updated)

    def _save_recent_notes(self, recent: List[str]) -> None:
        try:
            self.recent_file.write_text(
                json.dumps(recent[: self.max_recent], indent=2) + "\n",
                encoding="utf-8",
            )
        except OSError:
            pass

    def search(self, query: str, use_regex: bool = False) -> List[SearchMatch]:
        """Search notes by title and content with optional regex matching."""
        cleaned = query.strip()
        if not cleaned:
            return []

        if use_regex:
            try:
                pattern = re.compile(cleaned, re.IGNORECASE)
            except re.error as exc:
                raise NoteStoreError(f"Invalid regular expression: {exc}") from exc
        else:
            pattern = re.compile(re.escape(cleaned), re.IGNORECASE)

        results: List[SearchMatch] = []
        for title in self.list_titles():
            content = self.get_note(title)
            title_hits = len(pattern.findall(title))
            matching_lines: List[tuple[int, str]] = []
            content_hits = 0

            for line_no, line in enumerate(content.splitlines(), start=1):
                hits = len(pattern.findall(line))
                if hits > 0:
                    content_hits += hits
                    matching_lines.append((line_no, line))

            total_hits = title_hits + content_hits
            if total_hits > 0:
                results.append(
                    SearchMatch(
                        title=title,
                        content=content,
                        match_count=total_hits,
                        matching_lines=matching_lines,
                    )
                )

        # Rank title matches first, then higher match count, then alphabetical
        results.sort(
            key=lambda m: (
                0 if pattern.search(m.title) else 1,
                -m.match_count,
                m.title.casefold(),
            )
        )
        return results
