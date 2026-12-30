"""Unified Desktop GUI, CLI Search, and Local Web launcher for CTF Search."""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path
from typing import Optional

from core import (
    InvalidNoteTitleError,
    NoteExistsError,
    NoteNotFoundError,
    NoteStoreError,
    NotesStore,
)


THEMES = {
    "dark": {
        "bg": "#0f172a",
        "panel": "#1e293b",
        "surface": "#0b1220",
        "border": "#334155",
        "fg": "#e2e8f0",
        "muted": "#94a3b8",
        "accent": "#10b981",
        "accent_hover": "#059669",
        "danger": "#ef4444",
        "select_bg": "#065f46",
        "select_fg": "#ecfdf5",
        "highlight_bg": "#facc15",
        "highlight_fg": "#0f172a",
        "header_fg": "#38bdf8",
    },
    "light": {
        "bg": "#f1f5f9",
        "panel": "#ffffff",
        "surface": "#f8fafc",
        "border": "#cbd5e1",
        "fg": "#0f172a",
        "muted": "#64748b",
        "accent": "#059669",
        "accent_hover": "#047857",
        "danger": "#dc2626",
        "select_bg": "#d1fae5",
        "select_fg": "#065f46",
        "highlight_bg": "#fef08a",
        "highlight_fg": "#0f172a",
        "header_fg": "#0284c7",
    },
}


def run_cli_search(store: NotesStore, query: str, use_regex: bool = False) -> int:
    """Search notes from the terminal with ANSI highlights."""
    try:
        matches = store.search(query, use_regex=use_regex)
    except NoteStoreError as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1

    if not matches:
        print(f"No notes found matching '{query}'.")
        return 1

    pattern = re.compile(query if use_regex else re.escape(query), re.IGNORECASE)
    use_color = sys.stdout.isatty()

    def highlight(text: str) -> str:
        if not use_color:
            return text
        return pattern.sub(lambda m: f"\033[1;30;43m{m.group(0)}\033[0m", text)

    total_hits = sum(m.match_count for m in matches)
    print(f"Found {total_hits} match(es) across {len(matches)} note(s):\n")

    for match in matches:
        header = f"=== {match.title} ({match.match_count} hit{'s' if match.match_count != 1 else ''}) ==="
        print(f"\033[1;36m{header}\033[0m" if use_color else header)
        if match.matching_lines:
            for line_no, line in match.matching_lines:
                print(f"  {line_no:>3}: {highlight(line)}")
        else:
            preview = match.content.splitlines()[:3]
            for idx, line in enumerate(preview, start=1):
                print(f"  {idx:>3}: {line}")
        print()
    return 0


def run_cli_list(store: NotesStore) -> int:
    """List all note titles."""
    titles = store.list_titles()
    if not titles:
        print("No notes found.")
        return 0
    for title in titles:
        print(title)
    print(f"\nTotal: {len(titles)} note(s)")
    return 0


def run_cli_show(store: NotesStore, title: str) -> int:
    """Print a note's full content to stdout."""
    try:
        content = store.get_note(title)
    except NoteNotFoundError as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1
    store.record_recent(title)
    print(content)
    return 0


def launch_desktop_gui(store: NotesStore) -> None:
    """Launch the Tkinter Desktop GUI."""
    import tkinter as tk
    from tkinter import messagebox, scrolledtext, ttk

    class NoteEditorDialog(tk.Toplevel):
        """Modal multi-line dialog for creating or editing a note."""

        def __init__(
            self,
            parent: tk.Misc,
            mode_title: str,
            initial_title: str,
            initial_content: str,
            palette: dict[str, str],
            on_save,
        ) -> None:
            super().__init__(parent)
            self.on_save = on_save
            self.original_title = initial_title
            self.original_content = initial_content

            self.title(mode_title)
            self.geometry("780x560")
            self.minsize(520, 380)
            self.configure(bg=palette["bg"])
            self.transient(parent)
            self.grab_set()
            self.protocol("WM_DELETE_WINDOW", self._on_close)

            container = tk.Frame(self, bg=palette["bg"], padx=16, pady=14)
            container.pack(fill="both", expand=True)

            tk.Label(
                container,
                text="Note Title",
                bg=palette["bg"],
                fg=palette["fg"],
                font=("Segoe UI", 10, "bold"),
            ).pack(anchor="w")

            self.title_entry = tk.Entry(
                container,
                bg=palette["surface"],
                fg=palette["fg"],
                insertbackground=palette["fg"],
                relief="flat",
                highlightthickness=1,
                highlightbackground=palette["border"],
                highlightcolor=palette["accent"],
                font=("Segoe UI", 11),
            )
            self.title_entry.insert(0, initial_title)
            self.title_entry.pack(fill="x", ipady=6, pady=(4, 12))

            tk.Label(
                container,
                text="Cheat Sheet / Commands Content (Ctrl+S to save)",
                bg=palette["bg"],
                fg=palette["fg"],
                font=("Segoe UI", 10, "bold"),
            ).pack(anchor="w")

            self.content_text = scrolledtext.ScrolledText(
                container,
                wrap=tk.WORD,
                bg=palette["surface"],
                fg=palette["fg"],
                insertbackground=palette["fg"],
                relief="flat",
                highlightthickness=1,
                highlightbackground=palette["border"],
                highlightcolor=palette["accent"],
                font=("Consolas", 10),
                padx=10,
                pady=8,
            )
            self.content_text.insert("1.0", initial_content)
            self.content_text.pack(fill="both", expand=True, pady=(4, 12))

            btn_bar = tk.Frame(container, bg=palette["bg"])
            btn_bar.pack(fill="x")

            tk.Button(
                btn_bar,
                text="Save Note",
                command=self._save,
                bg=palette["accent"],
                fg="#ffffff",
                activebackground=palette["accent_hover"],
                activeforeground="#ffffff",
                relief="flat",
                font=("Segoe UI", 10, "bold"),
                padx=16,
                pady=6,
                cursor="hand2",
            ).pack(side="right", padx=(8, 0))

            tk.Button(
                btn_bar,
                text="Cancel",
                command=self._on_close,
                bg=palette["panel"],
                fg=palette["fg"],
                activebackground=palette["border"],
                activeforeground=palette["fg"],
                relief="flat",
                font=("Segoe UI", 10),
                padx=14,
                pady=6,
                cursor="hand2",
            ).pack(side="right")

            self.bind("<Control-s>", lambda _e: self._save())
            self.bind("<Escape>", lambda _e: self._on_close())
            (self.content_text if initial_title else self.title_entry).focus_set()

        def _save(self) -> None:
            new_title = self.title_entry.get().strip()
            new_content = self.content_text.get("1.0", "end-1c")
            if not new_title:
                messagebox.showwarning("Missing Title", "Please enter a note title.", parent=self)
                return
            if self.on_save(self.original_title, new_title, new_content, self):
                self.destroy()

        def _on_close(self) -> None:
            current_title = self.title_entry.get().strip()
            current_content = self.content_text.get("1.0", "end-1c")
            dirty = (current_title != self.original_title) or (current_content != self.original_content)
            if not dirty or messagebox.askokcancel(
                "Discard Changes?",
                "You have unsaved changes. Close without saving?",
                parent=self,
            ):
                self.destroy()

    class CTFNotesDesktopApp:
        def __init__(self, root: tk.Tk, notes_store: NotesStore) -> None:
            self.root = root
            self.store = notes_store
            self.theme_name = "dark"
            self.selected_title: Optional[str] = None
            self.regex_var = tk.BooleanVar(value=False)

            self.root.title("CTF Search — Notes & Cheat Sheet Manager")
            self.root.geometry("1220x740")
            self.root.minsize(860, 540)

            self._build_ui()
            self._apply_theme()
            self._bind_shortcuts()
            self.refresh_lists()

        def _palette(self) -> dict[str, str]:
            return THEMES[self.theme_name]

        def _build_ui(self) -> None:
            self.header_bar = tk.Frame(self.root, padx=16, pady=10)
            self.header_bar.pack(fill="x")

            self.brand_label = tk.Label(
                self.header_bar,
                text="CTF SEARCH  |  Cheat Sheet & Notes Manager",
                font=("Segoe UI", 12, "bold"),
            )
            self.brand_label.pack(side="left")

            self.theme_btn = tk.Button(
                self.header_bar,
                text="Light Theme",
                command=self.toggle_theme,
                relief="flat",
                font=("Segoe UI", 9, "bold"),
                padx=12,
                pady=4,
                cursor="hand2",
            )
            self.theme_btn.pack(side="right")

            self.main_pane = tk.PanedWindow(self.root, orient=tk.HORIZONTAL, sashwidth=6, bd=0)
            self.main_pane.pack(fill="both", expand=True, padx=12, pady=(0, 8))

            # Left Sidebar
            self.sidebar = tk.Frame(self.main_pane, padx=10, pady=10)
            self.main_pane.add(self.sidebar, minsize=240, width=300)

            self.recent_heading = tk.Label(self.sidebar, text="RECENT NOTES", font=("Segoe UI", 9, "bold"))
            self.recent_heading.pack(anchor="w", pady=(0, 4))

            self.recent_listbox = tk.Listbox(
                self.sidebar,
                height=6,
                selectmode=tk.SINGLE,
                exportselection=False,
                font=("Segoe UI", 10),
                bd=0,
                highlightthickness=1,
            )
            self.recent_listbox.pack(fill="x", pady=(0, 12))
            self.recent_listbox.bind("<<ListboxSelect>>", self.on_listbox_select)

            self.all_heading = tk.Label(self.sidebar, text="ALL NOTES", font=("Segoe UI", 9, "bold"))
            self.all_heading.pack(anchor="w", pady=(0, 4))

            list_wrap = tk.Frame(self.sidebar)
            list_wrap.pack(fill="both", expand=True)
            self.all_scrollbar = ttk.Scrollbar(list_wrap, orient="vertical")
            self.all_listbox = tk.Listbox(
                list_wrap,
                selectmode=tk.SINGLE,
                exportselection=False,
                font=("Segoe UI", 10),
                bd=0,
                highlightthickness=1,
                yscrollcommand=self.all_scrollbar.set,
            )
            self.all_scrollbar.config(command=self.all_listbox.yview)
            self.all_listbox.pack(side="left", fill="both", expand=True)
            self.all_scrollbar.pack(side="right", fill="y")
            self.all_listbox.bind("<<ListboxSelect>>", self.on_listbox_select)
            self.all_listbox.bind("<Double-Button-1>", lambda _e: self.open_edit_dialog())

            # Right Content Area
            self.content_panel = tk.Frame(self.main_pane, padx=12, pady=10)
            self.main_pane.add(self.content_panel, minsize=480)

            # Search row
            self.search_row = tk.Frame(self.content_panel)
            self.search_row.pack(fill="x", pady=(0, 10))

            self.search_entry = tk.Entry(
                self.search_row,
                font=("Segoe UI", 11),
                relief="flat",
                highlightthickness=1,
            )
            self.search_entry.pack(side="left", fill="x", expand=True, ipady=6)
            self.search_entry.bind("<KeyRelease>", self.perform_search)

            self.regex_check = tk.Checkbutton(
                self.search_row,
                text="Regex",
                variable=self.regex_var,
                command=self.perform_search,
                font=("Segoe UI", 9, "bold"),
                cursor="hand2",
            )
            self.regex_check.pack(side="left", padx=(8, 6))

            self.clear_search_btn = tk.Button(
                self.search_row,
                text="Clear",
                command=self.clear_search,
                relief="flat",
                font=("Segoe UI", 9, "bold"),
                padx=10,
                pady=5,
                cursor="hand2",
            )
            self.clear_search_btn.pack(side="left")

            # Action toolbar
            self.toolbar = tk.Frame(self.content_panel)
            self.toolbar.pack(fill="x", pady=(0, 10))

            self.add_btn = tk.Button(
                self.toolbar, text="+ Add Note", command=self.open_add_dialog,
                relief="flat", font=("Segoe UI", 9, "bold"), padx=12, pady=6, cursor="hand2"
            )
            self.add_btn.pack(side="left", padx=(0, 6))

            self.edit_btn = tk.Button(
                self.toolbar, text="Edit Note", command=self.open_edit_dialog,
                relief="flat", font=("Segoe UI", 9, "bold"), padx=12, pady=6, cursor="hand2"
            )
            self.edit_btn.pack(side="left", padx=(0, 6))

            self.copy_btn = tk.Button(
                self.toolbar, text="Copy Content", command=self.copy_current_content,
                relief="flat", font=("Segoe UI", 9, "bold"), padx=12, pady=6, cursor="hand2"
            )
            self.copy_btn.pack(side="left", padx=(0, 6))

            self.delete_btn = tk.Button(
                self.toolbar, text="Delete", command=self.delete_selected_note,
                relief="flat", font=("Segoe UI", 9, "bold"), padx=12, pady=6, cursor="hand2"
            )
            self.delete_btn.pack(side="left", padx=(0, 6))

            self.refresh_btn = tk.Button(
                self.toolbar, text="Refresh", command=self.refresh_notes,
                relief="flat", font=("Segoe UI", 9, "bold"), padx=12, pady=6, cursor="hand2"
            )
            self.refresh_btn.pack(side="left")

            self.viewer_title = tk.Label(
                self.content_panel,
                text="Select a note or start typing to search",
                font=("Segoe UI", 11, "bold"),
                anchor="w",
            )
            self.viewer_title.pack(fill="x", pady=(0, 6))

            self.text_area = scrolledtext.ScrolledText(
                self.content_panel,
                wrap=tk.WORD,
                state=tk.DISABLED,
                font=("Consolas", 10),
                bd=0,
                highlightthickness=1,
                padx=12,
                pady=10,
            )
            self.text_area.pack(fill="both", expand=True)

            # Status bar
            self.status_bar = tk.Label(
                self.root,
                text="Ready",
                anchor="w",
                font=("Segoe UI", 9),
                padx=14,
                pady=5,
            )
            self.status_bar.pack(fill="x")

        def _apply_theme(self) -> None:
            p = self._palette()
            self.root.configure(bg=p["bg"])
            self.header_bar.configure(bg=p["panel"])
            self.brand_label.configure(bg=p["panel"], fg=p["fg"])
            self.theme_btn.configure(
                bg=p["border"],
                fg=p["fg"],
                activebackground=p["accent"],
                activeforeground="#ffffff",
                text="Light Theme" if self.theme_name == "dark" else "Dark Theme",
            )
            self.main_pane.configure(bg=p["bg"])

            for frame in (self.sidebar, self.content_panel, self.search_row, self.toolbar):
                frame.configure(bg=p["panel"])

            for label in (self.recent_heading, self.all_heading):
                label.configure(bg=p["panel"], fg=p["muted"])

            self.viewer_title.configure(bg=p["panel"], fg=p["header_fg"])

            for lb in (self.recent_listbox, self.all_listbox):
                lb.configure(
                    bg=p["surface"],
                    fg=p["fg"],
                    selectbackground=p["select_bg"],
                    selectforeground=p["select_fg"],
                    highlightbackground=p["border"],
                    highlightcolor=p["accent"],
                )

            self.search_entry.configure(
                bg=p["surface"],
                fg=p["fg"],
                insertbackground=p["fg"],
                highlightbackground=p["border"],
                highlightcolor=p["accent"],
            )
            self.regex_check.configure(
                bg=p["panel"],
                fg=p["fg"],
                selectcolor=p["surface"],
                activebackground=p["panel"],
                activeforeground=p["fg"],
            )

            self.add_btn.configure(
                bg=p["accent"], fg="#ffffff", activebackground=p["accent_hover"], activeforeground="#ffffff"
            )
            self.delete_btn.configure(
                bg=p["danger"], fg="#ffffff", activebackground="#b91c1c", activeforeground="#ffffff"
            )
            for btn in (self.edit_btn, self.copy_btn, self.refresh_btn, self.clear_search_btn):
                btn.configure(
                    bg=p["border"], fg=p["fg"], activebackground=p["accent"], activeforeground="#ffffff"
                )

            self.text_area.configure(
                bg=p["surface"],
                fg=p["fg"],
                insertbackground=p["fg"],
                highlightbackground=p["border"],
                highlightcolor=p["accent"],
            )
            self.text_area.tag_config("highlight", background=p["highlight_bg"], foreground=p["highlight_fg"])
            self.text_area.tag_config("note_header", font=("Consolas", 10, "bold"), foreground=p["header_fg"])
            self.status_bar.configure(bg=p["panel"], fg=p["muted"])

        def _bind_shortcuts(self) -> None:
            self.root.bind("<Control-f>", lambda _e: (self.search_entry.focus_set(), self.search_entry.select_range(0, tk.END)))
            self.root.bind("<Control-n>", lambda _e: self.open_add_dialog())
            self.root.bind("<Control-e>", lambda _e: self.open_edit_dialog())
            self.root.bind("<F5>", lambda _e: self.refresh_notes())

        def set_status(self, message: str) -> None:
            self.status_bar.configure(text=message)

        def toggle_theme(self) -> None:
            self.theme_name = "light" if self.theme_name == "dark" else "dark"
            self._apply_theme()

        def refresh_lists(self, filtered_titles: Optional[list[str]] = None) -> None:
            all_titles = self.store.list_titles()
            shown_titles = filtered_titles if filtered_titles is not None else all_titles

            self.all_heading.configure(text=f"ALL NOTES ({len(shown_titles)}/{len(all_titles)})")
            self.all_listbox.delete(0, tk.END)
            for title in shown_titles:
                self.all_listbox.insert(tk.END, title)

            recent_titles = self.store.get_recent_notes()
            self.recent_listbox.delete(0, tk.END)
            for title in recent_titles:
                self.recent_listbox.insert(tk.END, title)

            if filtered_titles is None:
                self.set_status(f"Loaded {len(all_titles)} note(s) from {self.store.notes_dir}")

        def render_text(self, text: str, highlight_pattern: Optional[re.Pattern[str]] = None) -> None:
            self.text_area.config(state=tk.NORMAL)
            self.text_area.delete("1.0", tk.END)
            self.text_area.insert("1.0", text)

            # Style section headers in combined search results
            for idx, line in enumerate(text.splitlines(), start=1):
                if line.startswith("=== ") and line.endswith(" ==="):
                    self.text_area.tag_add("note_header", f"{idx}.0", f"{idx}.end")

            if highlight_pattern is not None:
                for line_idx, line in enumerate(text.splitlines(), start=1):
                    for match in highlight_pattern.finditer(line):
                        start_col, end_col = match.span()
                        if end_col > start_col:
                            self.text_area.tag_add("highlight", f"{line_idx}.{start_col}", f"{line_idx}.{end_col}")

            self.text_area.config(state=tk.DISABLED)

        def display_note(self, title: str) -> None:
            try:
                content = self.store.get_note(title)
            except NoteNotFoundError:
                self.viewer_title.configure(text="Note not found")
                self.render_text("This note no longer exists on disk.")
                return

            self.selected_title = title
            self.store.record_recent(title)
            self.viewer_title.configure(text=title)
            self.render_text(content)

            recent_titles = self.store.get_recent_notes()
            self.recent_listbox.delete(0, tk.END)
            for item in recent_titles:
                self.recent_listbox.insert(tk.END, item)
            self.set_status(f"Viewing '{title}' ({len(content.splitlines())} lines)")

        def on_listbox_select(self, event) -> None:
            widget = event.widget
            selection = widget.curselection()
            if not selection:
                return
            title = widget.get(selection[0])
            self.display_note(title)

        def open_add_dialog(self) -> None:
            NoteEditorDialog(
                self.root,
                mode_title="Add New CTF Note",
                initial_title="",
                initial_content="",
                palette=self._palette(),
                on_save=self._handle_create_note,
            )

        def _handle_create_note(self, _old: str, title: str, content: str, dialog: tk.Toplevel) -> bool:
            try:
                created = self.store.create_note(title, content)
            except (InvalidNoteTitleError, NoteExistsError) as exc:
                messagebox.showwarning("Cannot Create Note", str(exc), parent=dialog)
                return False
            self.refresh_lists()
            self.display_note(created)
            self.set_status(f"Created note '{created}'")
            return True

        def open_edit_dialog(self) -> None:
            if not self.selected_title:
                messagebox.showinfo("Select a Note", "Please select a note first to edit it.")
                return
            try:
                content = self.store.get_note(self.selected_title)
            except NoteNotFoundError:
                messagebox.showerror("Error", "Selected note was not found on disk.")
                self.refresh_lists()
                return

            NoteEditorDialog(
                self.root,
                mode_title=f"Edit Note — {self.selected_title}",
                initial_title=self.selected_title,
                initial_content=content,
                palette=self._palette(),
                on_save=self._handle_update_note,
            )

        def _handle_update_note(self, old_title: str, new_title: str, content: str, dialog: tk.Toplevel) -> bool:
            try:
                updated = self.store.update_note(old_title, new_title, content)
            except (InvalidNoteTitleError, NoteExistsError, NoteNotFoundError) as exc:
                messagebox.showwarning("Cannot Update Note", str(exc), parent=dialog)
                return False
            self.refresh_lists()
            self.display_note(updated)
            self.set_status(f"Saved changes to '{updated}'")
            return True

        def delete_selected_note(self) -> None:
            if not self.selected_title:
                messagebox.showinfo("Select a Note", "Please select a note to delete.")
                return
            title = self.selected_title
            if not messagebox.askyesno(
                "Confirm Delete",
                f"Delete note '{title}' from disk? This cannot be undone.",
            ):
                return
            try:
                self.store.delete_note(title)
            except NoteNotFoundError as exc:
                messagebox.showerror("Error", str(exc))
                return
            self.selected_title = None
            self.viewer_title.configure(text="Select a note or start typing to search")
            self.render_text("")
            self.refresh_lists()
            self.set_status(f"Deleted note '{title}'")

        def copy_current_content(self) -> None:
            content = self.text_area.get("1.0", "end-1c")
            if not content.strip():
                self.set_status("Nothing to copy.")
                return
            self.root.clipboard_clear()
            self.root.clipboard_append(content)
            self.set_status("Copied displayed note content to clipboard!")

        def clear_search(self) -> None:
            self.search_entry.delete(0, tk.END)
            self.perform_search()

        def perform_search(self, _event=None) -> None:
            query = self.search_entry.get().strip()
            if not query:
                self.refresh_lists()
                if self.selected_title and self.store.exists(self.selected_title):
                    self.display_note(self.selected_title)
                else:
                    self.viewer_title.configure(text="Select a note or start typing to search")
                    self.render_text("")
                return

            use_regex = bool(self.regex_var.get())
            try:
                matches = self.store.search(query, use_regex=use_regex)
                pattern = re.compile(query if use_regex else re.escape(query), re.IGNORECASE)
            except NoteStoreError as exc:
                self.set_status(str(exc))
                return

            self.refresh_lists(filtered_titles=[m.title for m in matches])

            if not matches:
                self.viewer_title.configure(text=f"Search: {query} (0 matches)")
                self.render_text(f"No notes found matching '{query}'.")
                self.set_status(f"No matches for '{query}'")
                return

            total_hits = sum(m.match_count for m in matches)
            self.viewer_title.configure(
                text=f"Search Results for '{query}' — {total_hits} hit(s) in {len(matches)} note(s)"
            )
            blocks = [f"=== {m.title} ({m.match_count} hits) ===\n{m.content.rstrip()}\n" for m in matches]
            self.render_text("\n".join(blocks), highlight_pattern=pattern)
            self.set_status(f"Found {total_hits} match(es) across {len(matches)} note(s)")

        def refresh_notes(self) -> None:
            self.search_entry.delete(0, tk.END)
            self.refresh_lists()
            if self.selected_title and self.store.exists(self.selected_title):
                self.display_note(self.selected_title)
            else:
                self.selected_title = None
                self.viewer_title.configure(text="Select a note or start typing to search")
                self.render_text("")
            self.set_status("Notes reloaded from disk.")

    root = tk.Tk()
    CTFNotesDesktopApp(root, store)
    root.mainloop()


def build_arg_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="ctf-search",
        description="CTF Search — Desktop GUI, Local Web UI, and CLI search for CTF cheat sheets.",
    )
    parser.add_argument(
        "--notes-dir",
        type=Path,
        default=None,
        help="Custom directory containing CTF note files (defaults to ./notes).",
    )

    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--web", action="store_true", help="Launch the local web server and open the browser UI.")
    mode.add_argument("--search", metavar="QUERY", help="Search all notes from the command line.")
    mode.add_argument("--list", action="store_true", help="List all available note titles.")
    mode.add_argument("--show", metavar="TITLE", help="Print a specific note to stdout.")

    parser.add_argument("--regex", action="store_true", help="Treat --search QUERY as a regular expression.")
    parser.add_argument("--host", default="127.0.0.1", help="Host for --web mode (default: 127.0.0.1).")
    parser.add_argument("--port", type=int, default=8080, help="Port for --web mode (default: 8080).")
    parser.add_argument("--no-browser", action="store_true", help="Do not auto-open the browser in --web mode.")
    return parser


def main(argv: Optional[list[str]] = None) -> int:
    parser = build_arg_parser()
    args = parser.parse_args(argv)
    store = NotesStore(notes_dir=args.notes_dir) if args.notes_dir else NotesStore()

    if args.search is not None:
        return run_cli_search(store, args.search, use_regex=args.regex)
    if args.list:
        return run_cli_list(store)
    if args.show is not None:
        return run_cli_show(store, args.show)
    if args.web:
        from web_server import run_web_server

        run_web_server(host=args.host, port=args.port, open_browser=not args.no_browser, store=store)
        return 0

    launch_desktop_gui(store)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
