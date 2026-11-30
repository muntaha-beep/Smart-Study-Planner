"""
Tests for modules/settings_manager.py (backup, restore, sample data, clearing).

Run from the project root:   python -m unittest tests.test_settings_manager -v
Every test uses its own temporary database, so your real study_planner.db is never touched.
"""

import os
import shutil
import sqlite3
import tempfile
import unittest
from datetime import date

import database
from database import DatabaseError
from modules.settings_manager import SettingsManager, SAMPLE_DATA


class TestSettingsManager(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.mkdtemp()
        database.DB_PATH = os.path.join(self.folder, "live.db")
        database.init_db()
        self.manager = SettingsManager()

    def tearDown(self):
        shutil.rmtree(self.folder, ignore_errors=True)

    def path(self, name):
        return os.path.join(self.folder, name)

    def counts(self):
        info = self.manager.database_info()
        return info["subjects"], info["topics"], info["sessions"]

    def make_session(self):
        topic = database.get_topics()[0]
        database.add_session(topic["topic_id"], topic["estimated_duration"], "2026-12-01", "09:00", "09:40")

    # ---------- information ----------
    def test_database_info_on_empty_database(self):
        info = self.manager.database_info()
        self.assertEqual(info["path"], database.DB_PATH)
        self.assertGreater(info["size_bytes"], 0)
        self.assertEqual(self.counts(), (0, 0, 0))

    # ---------- sample data ----------
    def test_sample_data_is_added_once(self):
        expected_topics = sum(len(topics) for _, _, topics in SAMPLE_DATA)
        self.assertEqual(self.manager.load_sample_data(date(2026, 12, 1)), (5, expected_topics))
        self.assertEqual(self.counts()[:2], (5, expected_topics))
        self.assertEqual(self.manager.load_sample_data(date(2026, 12, 1)), (0, 0))  # nothing duplicated
        self.assertEqual(self.counts()[:2], (5, expected_topics))

    def test_sample_data_deadlines_come_from_the_given_day(self):
        self.manager.load_sample_data(date(2026, 12, 1))
        by_name = {t["topic_name"]: t for t in database.get_topics()}
        self.assertEqual(by_name["SQL Queries"]["deadline"], "2026-12-02")        # +1 day
        self.assertEqual(by_name["Transactions"]["deadline"], "2026-11-29")       # -2 days (overdue)
        self.assertIsNone(by_name["UML Diagrams"]["deadline"])                    # no deadline

    def test_sample_data_keeps_the_users_own_subject(self):
        own = database.add_subject("Operating Systems", "MY303", "my own description")
        database.add_topic(own, "My own topic", 20, "Low")
        self.manager.load_sample_data(date(2026, 12, 1))
        subject = database.get_subject(own)
        self.assertEqual(subject["course_code"], "MY303")
        self.assertEqual(subject["description"], "my own description")
        names = [t["topic_name"] for t in database.get_topics(subject_id=own)]
        self.assertIn("My own topic", names)
        self.assertIn("Process Scheduling", names)  # sample topics were added to it

    # ---------- clearing ----------
    def test_clear_sessions_keeps_topics(self):
        self.manager.load_sample_data()
        self.make_session()
        self.assertEqual(self.manager.clear_sessions(), 1)
        self.assertEqual(self.counts()[2], 0)
        self.assertGreater(self.counts()[1], 0)

    def test_clear_all_data(self):
        self.manager.load_sample_data()
        self.make_session()
        result = self.manager.clear_all_data()
        self.assertEqual(result["subjects"], 5)
        self.assertEqual(result["sessions"], 1)
        self.assertEqual(self.counts(), (0, 0, 0))
        self.assertEqual(self.manager.clear_all_data(), {"subjects": 0, "topics": 0, "sessions": 0})

    # ---------- backup ----------
    def test_backup_creates_a_valid_copy(self):
        self.manager.load_sample_data()
        backup = self.path("backup.db")
        self.manager.backup_database(backup)
        self.assertTrue(self.manager._is_sqlite_file(backup))
        self.manager.check_backup_file(backup)  # does not raise
        connection = sqlite3.connect(backup)
        topics = connection.execute("SELECT COUNT(*) FROM topics").fetchone()[0]
        connection.close()
        self.assertEqual(topics, self.counts()[1])

    def test_backup_can_replace_an_older_backup(self):
        backup = self.path("backup.db")
        self.manager.backup_database(backup)
        self.manager.load_sample_data()
        self.manager.backup_database(backup)
        connection = sqlite3.connect(backup)
        subjects = connection.execute("SELECT COUNT(*) FROM subjects").fetchone()[0]
        connection.close()
        self.assertEqual(subjects, 5)

    def test_backup_never_overwrites_a_file_that_is_not_a_database(self):
        notes = self.path("notes.txt")
        with open(notes, "w") as handle:
            handle.write("my important notes")
        with self.assertRaises(DatabaseError):
            self.manager.backup_database(notes)
        with open(notes) as handle:
            self.assertEqual(handle.read(), "my important notes")

    def test_backup_rejects_bad_destinations(self):
        for destination in ["", "   ", database.DB_PATH]:
            with self.subTest(destination=destination):
                with self.assertRaises(DatabaseError):
                    self.manager.backup_database(destination)

    # ---------- restore ----------
    def test_restore_brings_back_the_backup_and_keeps_a_safety_copy(self):
        self.manager.load_sample_data()
        self.make_session()
        before = self.counts()
        backup = self.path("backup.db")
        self.manager.backup_database(backup)

        self.manager.clear_all_data()
        self.assertEqual(self.counts(), (0, 0, 0))

        safety = self.manager.restore_database(backup)
        self.assertEqual(self.counts(), before)
        self.assertTrue(os.path.exists(safety))
        self.assertTrue(safety.endswith(".before_restore"))
        connection = sqlite3.connect(safety)  # the safety copy holds the data from before the restore
        self.assertEqual(connection.execute("SELECT COUNT(*) FROM topics").fetchone()[0], 0)
        connection.close()

    def test_restored_data_works_normally(self):
        self.manager.load_sample_data()
        backup = self.path("backup.db")
        self.manager.backup_database(backup)
        self.manager.clear_all_data()
        self.manager.restore_database(backup)
        subject_id = database.get_all_subjects()[0]["subject_id"]
        database.add_topic(subject_id, "A new topic", 25, "Low")  # foreign keys and inserts still work
        with self.assertRaises(DatabaseError):
            database.add_topic(999, "No such subject", 25, "Low")

    def test_restore_rejects_bad_files_and_changes_nothing(self):
        self.manager.load_sample_data()
        before = self.counts()

        garbage = self.path("garbage.db")
        with open(garbage, "wb") as handle:
            handle.write(b"not a database at all, just text" * 10)

        wrong_tables = self.path("wrong_tables.db")
        connection = sqlite3.connect(wrong_tables)
        connection.execute("CREATE TABLE something_else (a)")
        connection.commit()
        connection.close()

        old_columns = self.path("old_columns.db")
        connection = sqlite3.connect(old_columns)
        for table, column in [("subjects", "subject_id"), ("topics", "topic_id"),
                              ("study_sessions", "session_id")]:
            connection.execute("CREATE TABLE " + table + " (" + column + ")")
        connection.commit()
        connection.close()

        for label, path in [("empty", ""), ("missing", self.path("missing.db")),
                            ("live database", database.DB_PATH), ("folder", self.folder),
                            ("text", garbage), ("wrong tables", wrong_tables),
                            ("old columns", old_columns)]:
            with self.subTest(case=label):
                with self.assertRaises(DatabaseError):
                    self.manager.restore_database(path)
        self.assertEqual(self.counts(), before)
        self.assertFalse(os.path.exists(database.DB_PATH + ".before_restore"))


if __name__ == "__main__":
    unittest.main()