"""
settings_manager.py - database tools for the Settings page (Phase 5).

Back up and restore the database file, load sample data for a demonstration,
and clear data. The Settings page only calls this class.
Every problem is reported by raising DatabaseError with a friendly message.
"""

import os
import sqlite3
from datetime import date, timedelta

import database
from database import DatabaseError

SQLITE_HEADER = b"SQLite format 3\x00"

# The tables and columns a backup file must have before it can be restored.
REQUIRED_COLUMNS = {
    "subjects": {"subject_id", "subject_name", "course_code", "description"},
    "topics": {"topic_id", "subject_id", "topic_name", "estimated_duration", "priority",
               "deadline", "status", "created_at"},
    "study_sessions": {"session_id", "topic_id", "session_date", "start_time", "end_time",
                       "allocated_duration", "status"},
}

# (subject, course code, [(topic, minutes, priority, days from today or None), ...])
SAMPLE_DATA = [
    ("Data Structures and Algorithms", "CSE201", [
        ("Arrays and Linked Lists", 40, "High", 2), ("Stacks and Queues", 35, "Medium", 4),
        ("Trees", 60, "High", 6), ("Graphs", 55, "High", 10)]),
    ("Database Management Systems", "CSE301", [
        ("ER Modeling", 30, "Medium", 3), ("SQL Queries", 50, "High", 1),
        ("Normalization", 45, "Medium", 8), ("Transactions", 40, "Low", -2)]),
    ("Operating Systems", "CSE303", [
        ("Process Scheduling", 45, "High", 5), ("Memory Management", 50, "Medium", 9),
        ("Deadlocks", 30, "Low", 14)]),
    ("Software Engineering", "CSE305", [
        ("Requirements Analysis", 30, "Medium", 7), ("UML Diagrams", 40, "Low", None)]),
    ("Computer Networks", "CSE401", [
        ("OSI Model", 25, "Medium", 4), ("TCP/IP", 45, "High", 7), ("Routing", 50, "Medium", 11)]),
]


class SettingsManager:
    """Information, backup, restore, sample data and clearing."""

    # ------------------------------------------------------------------
    # Information
    # ------------------------------------------------------------------
    def database_info(self):
        """Where the database is, how big it is and how many records it holds."""
        path = database.DB_PATH
        size = os.path.getsize(path) if os.path.exists(path) else 0
        return {
            "path": path,
            "size_bytes": size,
            "subjects": len(database.get_all_subjects()),
            "topics": len(database.get_topics()),
            "sessions": len(database.get_sessions()),
        }

    # ------------------------------------------------------------------
    # Backup and restore
    # ------------------------------------------------------------------
    def _is_sqlite_file(self, path):
        try:
            with open(path, "rb") as handle:
                return handle.read(16) == SQLITE_HEADER
        except OSError:
            return False

    def _same_file(self, first, second):
        return os.path.normcase(os.path.abspath(first)) == os.path.normcase(os.path.abspath(second))

    def backup_database(self, destination):
        """Save a copy of the whole database to `destination`."""
        destination = (destination or "").strip()
        if destination == "":
            raise DatabaseError("Choose where to save the backup.")
        if self._same_file(destination, database.DB_PATH):
            raise DatabaseError("Choose a different file than the live database.")
        if os.path.exists(destination):
            if os.path.getsize(destination) > 0 and not self._is_sqlite_file(destination):
                raise DatabaseError("That file already exists and is not a database backup, "
                                    "so it was not overwritten.")
            try:
                os.remove(destination)
            except OSError as error:
                raise DatabaseError("Could not replace the old file: " + str(error))

        source = target = None
        try:
            source = sqlite3.connect(database.DB_PATH)
            target = sqlite3.connect(destination)
            source.backup(target)  # a safe copy even while the database is in use
        except (sqlite3.Error, OSError) as error:
            raise DatabaseError("The backup failed: " + str(error))
        finally:
            for connection in (source, target):
                if connection is not None:
                    connection.close()

    def check_backup_file(self, path):
        """Raise DatabaseError unless `path` is a usable backup of this application."""
        path = (path or "").strip()
        if path == "":
            raise DatabaseError("Choose a backup file.")
        if not os.path.isfile(path):
            raise DatabaseError("That file does not exist.")
        if self._same_file(path, database.DB_PATH):
            raise DatabaseError("That is the live database. Choose a different backup file.")
        if not self._is_sqlite_file(path):
            raise DatabaseError("That file is not a database backup.")

        connection = None
        try:
            connection = sqlite3.connect(path)
            tables = {row[0] for row in connection.execute(
                "SELECT name FROM sqlite_master WHERE type = 'table'")}
            for table, columns in REQUIRED_COLUMNS.items():
                if table not in tables:
                    raise DatabaseError("This is not a Smart Study Planner backup (table '"
                                        + table + "' is missing).")
                found = {row[1] for row in connection.execute("PRAGMA table_info(" + table + ")")}
                if not columns.issubset(found):
                    raise DatabaseError("This backup was made by a different version "
                                        "(table '" + table + "' has other columns).")
            if connection.execute("PRAGMA integrity_check").fetchone()[0] != "ok":
                raise DatabaseError("The backup file is damaged.")
            if connection.execute("PRAGMA foreign_key_check").fetchall():
                raise DatabaseError("The backup contains records that point to missing data.")
        except sqlite3.Error as error:
            raise DatabaseError("The backup could not be read: " + str(error))
        finally:
            if connection is not None:
                connection.close()

    def restore_database(self, source_path):
        """
        Replace ALL current data with the data of a backup file.
        A safety copy of the current data is saved first. Returns its path.
        """
        self.check_backup_file(source_path)
        safety_path = database.DB_PATH + ".before_restore"
        if os.path.exists(safety_path):
            os.remove(safety_path)
        self.backup_database(safety_path)

        source = target = None
        try:
            source = sqlite3.connect(source_path)
            target = sqlite3.connect(database.DB_PATH)
            source.backup(target)
        except (sqlite3.Error, OSError) as error:
            raise DatabaseError("The restore failed: " + str(error)
                                + "\nYour previous data is saved in " + safety_path)
        finally:
            for connection in (source, target):
                if connection is not None:
                    connection.close()
        database.init_db()
        return safety_path

    # ------------------------------------------------------------------
    # Sample data and clearing
    # ------------------------------------------------------------------
    def load_sample_data(self, today=None):
        """
        Add sample subjects and topics (deadlines are counted from today).
        Things that already exist are skipped. Returns (subjects added, topics added).
        """
        today = today or date.today()
        existing = {s["subject_name"].lower(): s["subject_id"] for s in database.get_all_subjects()}
        subjects_added = 0
        topics_added = 0
        for name, code, topics in SAMPLE_DATA:
            subject_id = existing.get(name.lower())
            if subject_id is None:
                try:
                    subject_id = database.add_subject(name, code, "Sample subject")
                except DatabaseError:
                    continue  # for example the course code is used by another subject
                subjects_added += 1
            for topic_name, minutes, priority, days in topics:
                deadline = "" if days is None else (today + timedelta(days=days)).strftime("%Y-%m-%d")
                try:
                    database.add_topic(subject_id, topic_name, minutes, priority, deadline)
                    topics_added += 1
                except DatabaseError:
                    continue  # the topic already exists in this subject
        return subjects_added, topics_added

    def clear_sessions(self):
        """Delete every saved study session. Returns how many were deleted."""
        sessions = database.get_sessions()
        for session in sessions:
            database.delete_session(session["session_id"])
        return len(sessions)

    def clear_all_data(self):
        """Delete all subjects (and with them every topic and session). Returns the counts."""
        before = self.database_info()
        for subject in database.get_all_subjects():
            database.delete_subject(subject["subject_id"])
        return {"subjects": before["subjects"], "topics": before["topics"],
                "sessions": before["sessions"]}