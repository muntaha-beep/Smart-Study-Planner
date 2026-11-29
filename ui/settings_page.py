"""
settings_page.py - the Settings page (Phase 5).

Database information, backup and restore, sample data for a demonstration,
clearing data, and facts about the application. This page only talks to
SettingsManager; it never writes SQL.
"""

import os
import subprocess
import sys
import sqlite3
import tkinter as tk
from datetime import date
from tkinter import ttk, filedialog

from database import DatabaseError
from modules.settings_manager import SettingsManager
from ui import styles

APP_VERSION = "1.0"


def format_size(size_bytes):
    """32768 -> '32.0 KB'"""
    if size_bytes < 1024:
        return str(size_bytes) + " B"
    if size_bytes < 1024 * 1024:
        return str(round(size_bytes / 1024, 1)) + " KB"
    return str(round(size_bytes / (1024 * 1024), 1)) + " MB"


class SettingsPage(ttk.Frame):
    def __init__(self, parent, app):
        super().__init__(parent)
        self.app = app
        self.manager = SettingsManager()

        styles.PageHeader(self, "Settings",
                          "Your data file, backups, sample data and information about the application"
                          ).pack(anchor="w")
        scroll = styles.ScrollableFrame(self)
        scroll.pack(fill="both", expand=True, pady=(14, 0))
        self.body = scroll.body
        self._build_database_card()
        self._build_backup_card()
        self._build_sample_card()
        self._build_danger_card()
        self._build_about_card()

    # ------------------------------------------------------------------
    # Building the page
    # ------------------------------------------------------------------
    def _section(self, title, description):
        """A white card with a heading and a grey explanation. Returns the area for widgets."""
        card = styles.Card(self.body)
        card.pack(fill="x", pady=(0, 12), padx=(0, 4))
        inner = ttk.Frame(card, style="Card.TFrame", padding=16)
        inner.pack(fill="x")
        ttk.Label(inner, text=title, style="Card.TLabel", font=styles.FONT_HEADING).pack(anchor="w")
        label = ttk.Label(inner, text=description, style="CardMuted.TLabel", justify="left",
                          wraplength=640)
        label.pack(anchor="w", pady=(2, 10), fill="x")
        inner.bind("<Configure>", lambda e: label.config(wraplength=max(300, e.width - 40)))
        return inner

    def _build_database_card(self):
        inner = self._section("Database", "All your subjects, topics and sessions are stored in this "
                              "file on your computer. No internet connection is needed.")
        self.path_var = tk.StringVar()
        entry = ttk.Entry(inner, textvariable=self.path_var, state="readonly")
        entry.pack(fill="x")
        self.stats_label = ttk.Label(inner, text="", style="Card.TLabel")
        self.stats_label.pack(anchor="w", pady=(8, 10))
        buttons = ttk.Frame(inner, style="Card.TFrame")
        buttons.pack(anchor="w")
        ttk.Button(buttons, text="Copy path", command=self.copy_path).pack(side="left", padx=(0, 8))
        ttk.Button(buttons, text="Open folder", command=self.open_folder).pack(side="left")

    def _build_backup_card(self):
        inner = self._section("Backup and restore",
                              "A backup is a complete copy of your data. Restoring replaces ALL current "
                              "data with the backup; your current data is first saved next to the "
                              "database as 'study_planner.db.before_restore'.")
        buttons = ttk.Frame(inner, style="Card.TFrame")
        buttons.pack(anchor="w")
        ttk.Button(buttons, text="Back up database...", style="Primary.TButton",
                   command=self.backup).pack(side="left", padx=(0, 8))
        ttk.Button(buttons, text="Restore from backup...", command=self.restore).pack(side="left")

    def _build_sample_card(self):
        inner = self._section("Sample data",
                              "Adds 5 subjects with 16 topics (with deadlines counted from today) so you can "
                              "try the planner, the schedule and the algorithms straight away. Things you "
                              "already have are not changed or duplicated.")
        ttk.Button(inner, text="Load sample data", style="Success.TButton",
                   command=self.load_sample).pack(anchor="w")

    def _build_danger_card(self):
        inner = self._section("Clear data", "These actions cannot be undone. Make a backup first if you "
                              "might need the data again.")
        buttons = ttk.Frame(inner, style="Card.TFrame")
        buttons.pack(anchor="w")
        ttk.Button(buttons, text="Delete all saved sessions",
                   command=self.clear_sessions).pack(side="left", padx=(0, 8))
        ttk.Button(buttons, text="Delete ALL study data", style="Danger.TButton",
                   command=self.clear_all).pack(side="left")

    def _build_about_card(self):
        inner = self._section("About", "")
        lines = [
            styles.APP_TITLE + "  -  version " + APP_VERSION,
            "A desktop application that plans study time with sorting, greedy and dynamic "
            "programming algorithms.",
            "Python " + sys.version.split()[0] + "   |   Tkinter " + str(tk.TkVersion)
            + "   |   SQLite " + sqlite3.sqlite_version,
            "Algorithms: Merge Sort, Insertion Sort, Quick Sort, Heap Sort, Activity Selection, "
            "Fractional Knapsack, 0/1 Knapsack, Rod Cutting, Longest Common Subsequence.",
        ]
        for line in lines:
            ttk.Label(inner, text=line, style="Card.TLabel", wraplength=640,
                      justify="left").pack(anchor="w", pady=2)

    # ------------------------------------------------------------------
    # Showing data
    # ------------------------------------------------------------------
    def refresh(self):
        """Called by the main window every time this page is opened."""
        info = self.manager.database_info()
        self.path_var.set(info["path"])
        self.stats_label.config(text="Size " + format_size(info["size_bytes"]) + "   |   "
                                + str(info["subjects"]) + " subject(s)   |   "
                                + str(info["topics"]) + " topic(s)   |   "
                                + str(info["sessions"]) + " session(s)")

    def _data_changed(self):
        """Data was replaced or removed: update every page that has been opened."""
        self.app.refresh_pages()
        self.refresh()

    # ------------------------------------------------------------------
    # Buttons
    # ------------------------------------------------------------------
    def copy_path(self):
        self.clipboard_clear()
        self.clipboard_append(self.path_var.get())
        styles.show_info("The path was copied to the clipboard.")

    def open_folder(self):
        folder = os.path.dirname(self.path_var.get())
        try:
            if hasattr(os, "startfile"):          # Windows
                os.startfile(folder)
            elif sys.platform == "darwin":        # macOS
                subprocess.run(["open", folder], check=False)
            else:                                 # Linux
                subprocess.run(["xdg-open", folder], check=False)
        except OSError as error:
            styles.show_error("Could not open the folder: " + str(error))

    def backup(self):
        suggestion = "study_planner_backup_" + date.today().strftime("%Y-%m-%d") + ".db"
        path = filedialog.asksaveasfilename(
            title="Save a backup of the database", defaultextension=".db", initialfile=suggestion,
            filetypes=[("Database files", "*.db"), ("All files", "*.*")])
        if not path:  # the dialog was cancelled
            return
        try:
            self.manager.backup_database(path)
        except DatabaseError as error:
            styles.show_error(error)
            return
        styles.show_info("Backup saved to:\n" + path)

    def restore(self):
        path = filedialog.askopenfilename(
            title="Choose a backup file", filetypes=[("Database files", "*.db"), ("All files", "*.*")])
        if not path:
            return
        try:
            self.manager.check_backup_file(path)
        except DatabaseError as error:
            styles.show_error(error)
            return
        if not styles.ask_yes_no("Replace ALL current data with this backup?\n\n" + path + "\n\n"
                                 "Your current data will be saved first as "
                                 "'study_planner.db.before_restore'."):
            return
        try:
            safety_path = self.manager.restore_database(path)
        except DatabaseError as error:
            styles.show_error(error)
            return
        self._data_changed()
        styles.show_info("The backup was restored.\n\nYour previous data was saved as:\n" + safety_path)

    def load_sample(self):
        subjects, topics = self.manager.load_sample_data()
        self._data_changed()
        if subjects == 0 and topics == 0:
            styles.show_info("The sample data is already there. Nothing was added.")
        else:
            styles.show_info("Added " + str(subjects) + " subject(s) and " + str(topics)
                             + " topic(s). Open the Dashboard to see them.")

    def clear_sessions(self):
        if not styles.ask_yes_no("Delete ALL saved study sessions?\n\n"
                                 "Your subjects and topics are kept."):
            return
        count = self.manager.clear_sessions()
        self._data_changed()
        styles.show_info(str(count) + " session(s) deleted.")

    def clear_all(self):
        if not styles.ask_yes_no("Delete ALL subjects, topics and sessions?\n\n"
                                 "This cannot be undone."):
            return
        if not styles.ask_yes_no("Are you absolutely sure?\n\nEverything will be erased."):
            return
        counts = self.manager.clear_all_data()
        self._data_changed()
        styles.show_info("Deleted " + str(counts["subjects"]) + " subject(s), " + str(counts["topics"])
                         + " topic(s) and " + str(counts["sessions"]) + " session(s).")