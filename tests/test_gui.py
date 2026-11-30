"""
Tests for the whole graphical application (Phase 7).

A real window is created and the pages are driven like a user would: typing in
boxes, clicking buttons, choosing rows. Message boxes and file dialogs are
replaced by test versions so nothing pops up and nothing waits for a click.

Run from the project root:   python -m unittest tests.test_gui -v
These tests need a screen (they are skipped automatically if there is none).
Every test uses its own temporary database, so your real study_planner.db is never touched.
"""

import contextlib
import io
import os
import shutil
import sys
import tempfile
import tkinter as tk
import types
import unittest
from datetime import date, timedelta

import database
from database import DatabaseError
import main
from ui import styles, settings_page
from ui.algorithm_page import ALGORITHMS


def setUpModule():
    try:
        probe = tk.Tk()
        probe.destroy()
    except tk.TclError:
        raise unittest.SkipTest("No screen is available for the window tests.")


class GuiTestCase(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.mkdtemp()
        database.DB_PATH = os.path.join(self.folder, "gui_test.db")
        database.init_db()

        # Replace message boxes and file dialogs; remember what the program showed.
        self.errors, self.infos, self.warnings, self.questions = [], [], [], []
        self.answers = []  # answers to yes/no questions, first in first out (default: Yes)
        self.dialog = {"save": "", "open": ""}
        self._saved = (styles.show_error, styles.show_info, styles.show_warning, styles.ask_yes_no,
                       settings_page.filedialog.asksaveasfilename, settings_page.filedialog.askopenfilename)
        styles.show_error = lambda message: self.errors.append(str(message))
        styles.show_info = lambda message: self.infos.append(str(message))
        styles.show_warning = lambda message: self.warnings.append(str(message))
        styles.ask_yes_no = self._ask
        settings_page.filedialog.asksaveasfilename = lambda **options: self.dialog["save"]
        settings_page.filedialog.askopenfilename = lambda **options: self.dialog["open"]

        self.app = main.App()
        self.app.geometry("1200x740+0+0")
        self.pump()

    def tearDown(self):
        try:
            self.app.destroy()
        except tk.TclError:
            pass
        (styles.show_error, styles.show_info, styles.show_warning, styles.ask_yes_no,
         settings_page.filedialog.asksaveasfilename,
         settings_page.filedialog.askopenfilename) = self._saved
        shutil.rmtree(self.folder, ignore_errors=True)

    # ---------- helpers ----------
    def _ask(self, message):
        self.questions.append(str(message))
        return self.answers.pop(0) if self.answers else True

    def pump(self):
        self.app.update_idletasks()
        self.app.update()

    def open_page(self, name):
        self.app.show_page(name)
        self.pump()
        return self.app.pages[name]

    def rows(self, tree):
        return [tree.item(item, "values") for item in tree.get_children()]

    def day(self, offset=0):
        return (date.today() + timedelta(days=offset)).strftime("%Y-%m-%d")

    def make_subject(self, name="Data Structures", code="CSE201"):
        return database.add_subject(name, code)

    def make_topics(self, subject_id):
        """Five topics without deadlines: the best 120-minute plan is Arrays + Trees (value 10, 90 min)."""
        for name, minutes, priority in [("Arrays", 30, "High"), ("Trees", 60, "High"),
                                        ("SQL", 45, "Medium"), ("Graphs", 50, "Medium"),
                                        ("Sorting", 40, "Low")]:
            database.add_topic(subject_id, name, minutes, priority)

    def card(self, card):
        return card.value_label.cget("text"), card.note_label.cget("text")


# ======================================================================
# The window and the sidebar
# ======================================================================
class TestWindow(GuiTestCase):
    def test_every_page_opens_and_is_a_real_page(self):
        for name, _, _ in main.PAGES:
            with self.subTest(page=name):
                page = self.open_page(name)
                self.assertNotEqual(type(page).__name__, "MessagePage")
                self.assertEqual(self.app.current, name)
        self.assertEqual(self.errors, [])

    def test_sidebar_highlights_only_the_current_page(self):
        for name, _, _ in main.PAGES:
            self.open_page(name)
            active = [n for n, item in self.app.items.items() if item.active]
            self.assertEqual(active, [name])

    def test_keyboard_shortcuts(self):
        self.app.event_generate("<Control-Key-3>")
        self.pump()
        self.assertEqual(self.app.current, "Study Topics")
        self.app.event_generate("<Control-Key-7>")
        self.pump()
        self.assertEqual(self.app.current, "Algorithm Analysis")

    def test_starts_on_the_dashboard(self):
        self.assertEqual(self.app.current, "Dashboard")

    def test_exit_asks_first(self):
        self.answers = [False]
        self.app.exit_app()
        self.assertTrue(self.app.winfo_exists())
        self.assertIn("exit", self.questions[-1].lower())

    def test_a_broken_page_shows_a_message_instead_of_crashing(self):
        class Broken:
            def __init__(self, parent, app):
                raise RuntimeError("boom")

        module = types.ModuleType("ui.broken_test_page")
        module.BrokenPage = Broken
        sys.modules["ui.broken_test_page"] = module
        main.PAGES.append(("Broken", "ui.broken_test_page", "BrokenPage"))
        try:
            self.app.items["Broken"] = main.SidebarItem(self.app, "Broken", lambda: None)
            with contextlib.redirect_stderr(io.StringIO()):  # the app prints the error details; hide them here
                self.app.show_page("Broken")
            self.pump()
            self.assertIsInstance(self.app.pages["Broken"], main.MessagePage)
            self.assertEqual(self.app.current, "Broken")
        finally:
            main.PAGES.pop()
            del sys.modules["ui.broken_test_page"]


# ======================================================================
# Subjects page
# ======================================================================
class TestSubjectsPage(GuiTestCase):
    def setUp(self):
        super().setUp()
        self.page = self.open_page("Subjects")

    def add(self, name, code="", description=""):
        self.page.name_var.set(name)
        self.page.code_var.set(code)
        self.page.desc_var.set(description)
        self.page.add_button.invoke()
        self.pump()

    def test_add_edit_and_delete(self):
        self.add("Data Structures", "CSE201", "Trees and graphs")
        self.assertEqual(self.infos[-1], "Subject added successfully.")
        self.assertEqual(len(self.rows(self.page.tree)), 1)
        self.assertEqual(self.page.name_var.get(), "")  # form cleared

        subject_id = database.get_all_subjects()[0]["subject_id"]
        self.page.tree.selection_set(str(subject_id))
        self.pump()
        self.assertEqual(self.page.name_var.get(), "Data Structures")
        self.assertTrue(self.page.add_button.instate(["disabled"]))  # editing: Add is off

        self.page.name_var.set("Data Structures and Algorithms")
        self.page.save_button.invoke()
        self.pump()
        self.assertEqual(database.get_subject(subject_id)["subject_name"], "Data Structures and Algorithms")

        self.page.delete_button.invoke()
        self.pump()
        self.assertEqual(database.get_all_subjects(), [])
        self.assertIn("Delete the subject", self.questions[-1])

    def test_invalid_and_duplicate_input_show_errors_and_add_nothing(self):
        self.add("DBMS", "CSE301")
        before = len(self.errors)
        self.add("dbms")                 # duplicate name
        self.add("Other", "cse301")      # duplicate code
        self.add("")                     # empty name
        self.add("A" * 101)              # too long
        self.assertEqual(len(self.errors) - before, 4)
        self.assertEqual(len(self.rows(self.page.tree)), 1)

    def test_search_filters_as_you_type(self):
        self.add("Computer Networks", "CSE401")
        self.add("Software Engineering", "CSE305")
        self.page.search_var.set("network")
        self.pump()
        self.assertEqual([row[1] for row in self.rows(self.page.tree)], ["Computer Networks"])
        self.page.search_var.set("zzz")
        self.pump()
        self.assertEqual(self.rows(self.page.tree), [])
        self.assertIn("No subject matches", self.page.count_label.cget("text"))

    def test_deleting_a_subject_warns_about_its_topics_and_removes_them(self):
        subject_id = self.make_subject()
        self.make_topics(subject_id)
        self.page.refresh()
        self.page.tree.selection_set(str(subject_id))
        self.pump()
        self.page.delete_button.invoke()
        self.pump()
        self.assertIn("5 topic(s)", self.questions[-1])
        self.assertEqual(database.get_topics(), [])

    def test_declining_the_delete_keeps_the_subject(self):
        subject_id = self.make_subject()
        self.page.refresh()
        self.page.tree.selection_set(str(subject_id))
        self.pump()
        self.answers = [False]
        self.page.delete_button.invoke()
        self.assertEqual(len(database.get_all_subjects()), 1)

    def test_buttons_without_a_selection_only_warn(self):
        self.page.save_changes()
        self.page.delete_subject()
        self.assertEqual(self.warnings, ["Click a subject in the table first."] * 2)


# ======================================================================
# Topics page
# ======================================================================
class TestTopicsPage(GuiTestCase):
    def setUp(self):
        super().setUp()
        self.subject_id = self.make_subject()
        self.other_id = self.make_subject("DBMS", "CSE301")
        self.page = self.open_page("Study Topics")

    def add(self, subject, name, minutes, priority="Medium", deadline=""):
        self.page.subject_var.set(subject)
        self.page.name_var.set(name)
        self.page.duration_var.set(minutes)
        self.page.priority_var.set(priority)
        self.page.deadline_var.set(deadline)
        self.page.add_button.invoke()
        self.pump()

    def names(self):
        return [row[1] for row in self.rows(self.page.tree)]

    def test_add_topics_and_the_subject_stays_selected(self):
        self.add("Data Structures", "Arrays", "30", "High", self.day(3))
        self.assertEqual(self.infos[-1], "Topic added successfully.")
        self.assertEqual(self.names(), ["Arrays"])
        self.assertEqual(self.page.subject_var.get(), "Data Structures")
        self.assertEqual(self.page.name_var.get(), "")

    def test_invalid_input_shows_errors_and_adds_nothing(self):
        self.add("Data Structures", "Arrays", "30", "High")
        before = len(self.errors)
        for name, minutes, deadline in [("", "30", ""), ("X", "0", ""), ("X", "abc", ""), ("X", "30.5", ""),
                                        ("X", "2000", ""), ("X", "30", "05-12-2026"),
                                        ("X", "30", "2026-02-30"), ("arrays", "30", "")]:
            self.add("Data Structures", name, minutes, "High", deadline)
        self.assertEqual(len(self.errors) - before, 8)
        self.assertEqual(self.names(), ["Arrays"])

    def test_adding_without_a_subject_asks_for_one(self):
        database.delete_subject(self.subject_id)
        database.delete_subject(self.other_id)
        self.page.refresh()
        self.page.name_var.set("Arrays")
        self.page.duration_var.set("30")
        self.page.add_button.invoke()
        self.assertIn("choose a subject", self.warnings[-1])

    def test_filters_search_and_reset(self):
        self.add("Data Structures", "Arrays", "30", "High")
        self.add("Data Structures", "Trees", "60", "Low")
        self.add("DBMS", "SQL", "45", "High")
        self.page.filter_priority_var.set("High")
        self.pump()
        self.assertEqual(sorted(self.names()), ["Arrays", "SQL"])
        self.page.filter_subject_var.set("DBMS")
        self.pump()
        self.assertEqual(self.names(), ["SQL"])
        self.page.reset_filters()
        self.pump()
        self.assertEqual(len(self.names()), 3)
        self.page.search_var.set("tree")
        self.pump()
        self.assertEqual(self.names(), ["Trees"])

    def test_sorting_with_every_algorithm_gives_the_same_order(self):
        self.add("Data Structures", "Trees", "60", "Low", self.day(5))
        self.add("Data Structures", "Arrays", "30", "High", self.day(1))
        self.add("DBMS", "SQL", "45", "Medium")
        expected = {"Duration": ["Arrays", "SQL", "Trees"], "Name": ["Arrays", "SQL", "Trees"],
                    "Priority": ["Arrays", "SQL", "Trees"], "Deadline": ["Arrays", "Trees", "SQL"]}
        for algorithm in ["Merge Sort", "Insertion Sort", "Quick Sort", "Heap Sort"]:
            for criterion, order in expected.items():
                with self.subTest(algorithm=algorithm, criterion=criterion):
                    self.page.algorithm_var.set(algorithm)
                    self.page.sort_var.set(criterion)
                    self.pump()
                    self.assertEqual(self.names(), order)

    def test_edit_complete_and_delete(self):
        self.add("Data Structures", "Arrays", "30", "High")
        topic_id = database.get_topics()[0]["topic_id"]
        self.page.tree.selection_set(str(topic_id))
        self.pump()
        self.assertEqual(self.page.duration_var.get(), "30")

        self.page.duration_var.set("45")
        self.page.save_button.invoke()
        self.assertEqual(database.get_topic(topic_id)["estimated_duration"], 45)

        self.assertEqual(self.page.toggle_button.cget("text"), "Mark Completed")
        self.page.toggle_button.invoke()
        self.pump()
        self.assertEqual(database.get_topic(topic_id)["status"], "Completed")
        self.assertEqual(self.page.toggle_button.cget("text"), "Mark Pending")
        self.assertEqual(self.page.tree.item(str(topic_id), "tags"), ("Completed",))

        self.page.filter_status_var.set("Pending")  # the completed row is hidden, the form keeps working
        self.pump()
        self.assertFalse(self.page.tree.exists(str(topic_id)))
        self.page.toggle_button.invoke()
        self.pump()
        self.assertEqual(database.get_topic(topic_id)["status"], "Pending")

        self.page.delete_button.invoke()
        self.pump()
        self.assertEqual(database.get_topics(), [])

    def test_overdue_topics_are_marked(self):
        self.add("Data Structures", "Late", "30", "High", self.day(-3))
        self.assertIn("(overdue)", self.rows(self.page.tree)[0][5])

    def test_subject_list_follows_the_subjects_page(self):
        database.add_subject("Operating Systems", "CSE303")
        self.open_page("Subjects")
        self.open_page("Study Topics")
        self.assertIn("Operating Systems", list(self.page.subject_combo.cget("values")))


# ======================================================================
# Generate Study Plan page
# ======================================================================
class TestPlannerPage(GuiTestCase):
    def setUp(self):
        super().setUp()
        self.subject_id = self.make_subject()
        self.make_topics(self.subject_id)
        self.page = self.open_page("Generate Study Plan")

    def plan_rows(self):
        return self.rows(self.page.plan_tree)

    def test_default_plan_is_the_best_one(self):
        self.page.generate_plan()
        self.pump()
        self.assertEqual(sorted(row[1] for row in self.plan_rows()), ["Arrays", "Trees"])
        self.assertEqual(self.card(self.page.value_card)[0], "10")
        self.assertEqual(self.card(self.page.allocated_card), ("1h 30m", "90 min, 2 topic(s)"))
        self.assertEqual(self.card(self.page.remaining_card)[0], "30m")
        self.assertEqual(len(self.rows(self.page.skipped_tree)), 3)
        self.assertTrue(self.page.save_button.instate(["!disabled"]))

    def test_the_plan_never_uses_more_time_than_available_and_keeps_durations(self):
        for minutes in ["20", "30", "75", "120", "400", "1440"]:
            with self.subTest(minutes=minutes):
                self.page.time_var.set(minutes)
                self.page.generate_plan()
                self.pump()
                allocated = sum(int(row[6]) for row in self.plan_rows())
                self.assertLessEqual(allocated, int(minutes))
                for row in self.plan_rows():
                    self.assertEqual(row[5], row[6])  # estimated == allocated

    def test_hours_and_invalid_times(self):
        self.page.time_var.set("1.5")
        self.page.unit_var.set("hours")
        self.page.generate_plan()
        self.assertEqual(self.card(self.page.available_card)[0], "1h 30m")
        self.page.unit_var.set("minutes")
        before = len(self.errors)
        for text in ["", "abc", "0", "-5", "1.5", "2000"]:
            self.page.time_var.set(text)
            self.page.generate_plan()
        self.assertEqual(len(self.errors) - before, 6)

    def test_nothing_fits(self):
        self.page.time_var.set("10")
        self.page.generate_plan()
        self.pump()
        self.assertEqual(self.plan_rows(), [])
        self.assertEqual(len(self.rows(self.page.skipped_tree)), 5)
        self.assertTrue(self.page.save_button.instate(["disabled"]))
        self.assertIn("No topic fits", self.page.status_label.cget("text"))

    def test_start_time_gives_back_to_back_clock_times(self):
        self.page.start_var.set("09:00")
        self.page.generate_plan()
        self.pump()
        rows = self.plan_rows()
        self.assertEqual(rows[0][8], "09:00")
        for first, second in zip(rows, rows[1:]):
            self.assertEqual(first[9], second[8])
        self.page.start_var.set("9am")
        self.page.generate_plan()
        self.assertIn("HH:MM", self.errors[-1])

    def test_no_start_time_means_no_clock_times(self):
        self.page.generate_plan()
        for row in self.plan_rows():
            self.assertEqual((row[8], row[9]), ("-", "-"))

    def test_every_sorting_choice_gives_the_same_total_importance(self):
        totals = set()
        for criterion in ["Deadline", "Priority", "Duration", "Name"]:
            for algorithm in ["Merge Sort", "Insertion Sort", "Quick Sort", "Heap Sort"]:
                self.page.sort_var.set(criterion)
                self.page.algorithm_var.set(algorithm)
                self.page.generate_plan()
                totals.add(self.card(self.page.value_card)[0])
        self.assertEqual(totals, {"10"})

    def test_deadline_urgency_can_be_switched_off(self):
        database.add_topic(self.subject_id, "Urgent", 20, "Low", self.day(0))  # due today: +3
        self.page.time_var.set("1440")
        self.page.generate_plan()
        with_urgency = int(self.card(self.page.value_card)[0])
        self.page.urgency_var.set(False)
        self.page.generate_plan()
        without = int(self.card(self.page.value_card)[0])
        self.assertEqual(with_urgency - without, 3)

    def test_save_to_schedule_replaces_instead_of_duplicating(self):
        self.page.date_var.set(self.day(0))
        self.page.start_var.set("09:00")
        self.page.generate_plan()
        self.page.save_button.invoke()
        self.assertIn("2 session(s) saved", self.infos[-1])
        self.page.save_button.invoke()
        self.assertEqual(len(database.get_sessions()), 2)

    def test_a_clashing_plan_is_refused(self):
        self.page.date_var.set(self.day(0))
        self.page.start_var.set("09:00")
        self.page.generate_plan()
        self.page.save_button.invoke()
        first = database.get_sessions()[0]
        database.set_session_status(first["session_id"], "Completed")  # now it is kept on a new save
        self.page.generate_plan()
        self.page.plan["selected"][0]["start_time"] = first["start_time"]
        self.page.plan["selected"][0]["end_time"] = first["end_time"]
        self.page.save_button.invoke()
        self.assertIn("overlaps", self.errors[-1])

    def test_plan_for_one_subject_and_refresh(self):
        second = database.add_subject("DBMS", "CSE301")
        database.add_topic(second, "Joins", 20, "High")
        self.page.refresh()
        self.page.subject_var.set("DBMS")
        self.page.generate_plan()
        self.assertEqual([row[1] for row in self.plan_rows()], ["Joins"])
        # a topic is completed elsewhere: the plan updates itself when the page is opened again
        self.page.subject_var.set("All subjects")
        self.page.generate_plan()
        arrays = [t for t in database.get_topics() if t["topic_name"] == "Arrays"][0]
        database.set_topic_status(arrays["topic_id"], "Completed")
        self.open_page("Dashboard")
        self.open_page("Generate Study Plan")
        self.assertNotIn("Arrays", [row[1] for row in self.plan_rows()])

    def test_the_explanation_names_the_algorithms(self):
        self.page.start_var.set("09:00")
        self.page.generate_plan()
        text = self.page.how_text.get("1.0", "end")
        for phrase in ["Step 1", "0/1 Knapsack", "Activity Selection", "Merge Sort"]:
            self.assertIn(phrase, text)

    def test_without_topics(self):
        for topic in database.get_topics():
            database.delete_topic(topic["topic_id"])
        self.page.generate_plan()
        self.assertEqual(self.plan_rows(), [])
        self.assertIn("no pending topics", self.page.status_label.cget("text"))
        self.page.save_plan()
        self.assertIn("Generate a plan", self.warnings[-1])


# ======================================================================
# Study Schedule page
# ======================================================================
class TestSchedulePage(GuiTestCase):
    def setUp(self):
        super().setUp()
        self.subject_id = self.make_subject()
        self.make_topics(self.subject_id)
        planner = self.open_page("Generate Study Plan")
        planner.date_var.set(self.day(0))
        planner.start_var.set("09:00")
        planner.generate_plan()
        planner.save_button.invoke()
        self.page = self.open_page("Study Schedule")

    def test_the_saved_plan_is_listed_with_clock_times(self):
        rows = self.rows(self.page.tree)
        self.assertEqual(len(rows), 2)
        self.assertEqual(rows[0][2], "09:00-09:30")
        self.assertTrue(all(row[7] == "Pending" for row in rows))
        self.assertTrue(self.page.progress_row.text.cget("text").startswith("0 of 2"))

    def test_completing_a_session_completes_its_topic(self):
        item = self.page.tree.get_children()[0]
        self.page.tree.selection_set(item)
        self.pump()
        self.page.toggle_button.invoke()
        self.pump()
        session = [s for s in database.get_sessions() if str(s["session_id"]) == item][0]
        self.assertEqual(database.get_topic(session["topic_id"])["status"], "Completed")
        self.assertEqual(self.page.tree.item(item, "values")[7], "Completed")
        self.assertEqual(self.page.toggle_button.cget("text"), "Mark Pending")
        self.assertTrue(self.page.progress_row.text.cget("text").startswith("1 of 2"))
        self.page.toggle_button.invoke()  # and back again
        self.pump()
        self.assertEqual(database.get_topic(session["topic_id"])["status"], "Pending")

    def test_views(self):
        item = self.page.tree.get_children()[0]
        self.page.tree.selection_set(item)
        self.pump()
        self.page.toggle_button.invoke()
        self.page.view_var.set("All pending sessions")
        self.page._on_view_changed()
        self.pump()
        self.assertEqual(len(self.rows(self.page.tree)), 1)
        self.page.view_var.set("All sessions")
        self.page._on_view_changed()
        self.pump()
        self.assertEqual(len(self.rows(self.page.tree)), 2)
        self.assertTrue(self.page.date_entry.instate(["disabled"]))

    def test_date_navigation_and_bad_dates(self):
        self.page.next_button.invoke()
        self.pump()
        self.assertEqual(self.page.date_var.get(), self.day(1))
        self.assertEqual(self.rows(self.page.tree), [])
        self.assertIn("No sessions on", self.page.message_label.cget("text"))
        self.page.today_button.invoke()
        self.pump()
        self.assertEqual(len(self.rows(self.page.tree)), 2)
        before = len(self.errors)
        for text in ["31-12-2026", ""]:
            self.page.date_var.set(text)
            self.page.show_button.invoke()
        self.assertEqual(len(self.errors) - before, 2)

    def test_delete_a_session_keeps_the_topic(self):
        item = self.page.tree.get_children()[0]
        self.page.tree.selection_set(item)
        self.pump()
        self.page.delete_button.invoke()
        self.pump()
        self.assertEqual(len(self.rows(self.page.tree)), 1)
        self.assertEqual(len(database.get_topics()), 5)

    def test_an_overlap_is_reported(self):
        topic = database.get_topics()[0]
        database.add_session(topic["topic_id"], 30, self.day(0), "09:10", "09:40")
        self.page.refresh_table()
        self.assertTrue(self.page.message_label.cget("text").startswith("Warning"))


# ======================================================================
# Progress page and Dashboard
# ======================================================================
class TestProgressAndDashboard(GuiTestCase):
    def test_empty_database(self):
        progress = self.open_page("Progress Tracking")
        self.assertEqual(self.card(progress.overall_card)[0], "0.0%")
        dashboard = self.open_page("Dashboard")
        self.assertEqual(self.card(dashboard.subjects_card)[0], "0")
        self.assertEqual(self.rows(dashboard.deadline_tree), [])
        self.assertEqual(self.rows(dashboard.session_tree), [])

    def test_numbers_follow_the_data(self):
        subject_id = self.make_subject()
        self.make_topics(subject_id)
        dashboard = self.open_page("Dashboard")
        self.assertEqual(self.card(dashboard.topics_card)[0], "5")
        self.assertEqual(self.card(dashboard.pending_card)[0], "5")
        self.assertEqual(self.card(dashboard.hours_card)[0], "3.8 h")  # 225 minutes = 3.75 hours

        database.set_topic_status(database.get_topics()[0]["topic_id"], "Completed")
        dashboard = self.open_page("Dashboard")
        self.assertEqual(self.card(dashboard.completed_card)[0], "1")
        self.assertEqual(dashboard.progress_row.text.cget("text"), "1 of 5 topics (20.0%)")

        progress = self.open_page("Progress Tracking")
        self.assertEqual(self.card(progress.overall_card), ("20.0%", "1 of 5 topics"))
        self.assertEqual(self.card(progress.pending_card)[0], "4")
        self.assertEqual(len(progress.subject_area.body.winfo_children()), 1)

    def test_subject_progress_cards_include_empty_subjects(self):
        self.make_subject()
        self.make_subject("Operating Systems", "CSE303")
        progress = self.open_page("Progress Tracking")
        self.assertEqual(len(progress.subject_area.body.winfo_children()), 2)

    def test_dashboard_deadlines_and_todays_sessions(self):
        subject_id = self.make_subject()
        database.add_topic(subject_id, "Late", 30, "High", self.day(-3))
        database.add_topic(subject_id, "Today", 30, "High", self.day(0))
        database.add_topic(subject_id, "Soon", 30, "Low", self.day(2))
        database.add_topic(subject_id, "Never", 30, "Low")
        topic_id = database.get_topics()[0]["topic_id"]
        database.add_session(topic_id, 30, self.day(0), "09:00", "09:30")
        database.add_session(topic_id, 30, self.day(1), "09:00", "09:30")  # tomorrow: not shown today
        dashboard = self.open_page("Dashboard")
        due = [(row[0], row[3]) for row in self.rows(dashboard.deadline_tree)]
        self.assertEqual(due, [("Late", "3 days late"), ("Today", "today"), ("Soon", "in 2 days")])
        self.assertEqual(len(self.rows(dashboard.session_tree)), 1)

    def test_quick_action_buttons(self):
        dashboard = self.open_page("Dashboard")
        header = dashboard.winfo_children()[0]
        header.winfo_children()[1].invoke()
        self.assertEqual(self.app.current, "Generate Study Plan")
        self.open_page("Dashboard")
        header.winfo_children()[2].invoke()
        self.assertEqual(self.app.current, "Study Topics")


# ======================================================================
# Algorithm Analysis page
# ======================================================================
class TestAlgorithmPage(GuiTestCase):
    EXPECTED = {
        "merge": "OUTPUT - after sorting", "insertion": "OUTPUT - after sorting",
        "quick": "OUTPUT - after sorting", "heap": "OUTPUT - after sorting",
        "activity": "Maximum number of non-overlapping sessions: 4",
        "fractional": "COMPARE WITH 0/1 KNAPSACK",
        "knapsack": "DP TABLE",
        "rod": "Maximum total benefit 22",
        "lcs": "LCS length: 4",
    }

    def setUp(self):
        super().setUp()
        self.page = self.open_page("Algorithm Analysis")

    def output(self):
        return self.page.output_text.get("1.0", "end")

    def choose(self, key):
        self.page.tree.selection_set(key)
        self.pump()

    def test_overview_of_all_nine_algorithms(self):
        self.assertEqual(len(ALGORITHMS), 9)
        for spec in ALGORITHMS:
            with self.subTest(algorithm=spec["name"]):
                self.choose(spec["key"])
                self.assertEqual(self.page.title_label.cget("text"), spec["name"])
                for field in ["problem", "input", "output", "explanation", "time", "space", "used"]:
                    self.assertEqual(self.page.detail_labels[field].cget("text"), spec[field])

    def test_demonstration_of_every_algorithm_on_sample_data(self):
        for key, phrase in self.EXPECTED.items():
            with self.subTest(algorithm=key):
                self.choose(key)
                self.page.run_demo()
                self.pump()
                self.assertIn(phrase, self.output())
        self.assertEqual(self.errors, [])

    def test_sorting_demonstrations_on_every_column(self):
        for key in ["merge", "insertion", "quick", "heap"]:
            for column in ["Deadline", "Priority", "Duration", "Name"]:
                with self.subTest(algorithm=key, column=column):
                    self.choose(key)
                    self.page.criterion_var.set(column)
                    self.page.run_demo()
                    after = self.output().split("OUTPUT - after sorting")[1]
                    lines = [line for line in after.split("\n") if line.startswith("  ")]
                    self.assertEqual(len(lines), 6)
                    if column == "Duration":
                        self.assertIn("Arrays", lines[0])
                    if column == "Name":
                        names = [line.split()[1] for line in lines]
                        self.assertEqual(names, sorted(names, key=str.lower))

    def test_demonstrations_with_your_own_data(self):
        subject_id = self.make_subject()
        self.make_topics(subject_id)
        self.page.refresh()
        self.choose("knapsack")
        self.page.source_var.set("My study data")
        self.page.run_demo()
        self.assertIn("5 topics", self.output())
        self.assertIn("Total value 10", self.output())

    def test_your_own_data_is_required_for_my_study_data(self):
        for key in ["merge", "fractional", "knapsack"]:
            self.choose(key)
            self.page.source_var.set("My study data")
            before = len(self.errors)
            self.page.run_demo()
            self.assertEqual(len(self.errors) - before, 1, key)
            self.assertIn("no pending topics", self.errors[-1])

    def test_bad_inputs_are_rejected(self):
        self.choose("knapsack")
        for text in ["", "abc", "0", "-3", "1.5", "2000"]:
            before = len(self.errors)
            self.page.capacity_var.set(text)
            self.page.run_demo()
            self.assertEqual(len(self.errors) - before, 1, text)
        self.choose("rod")
        self.page.capacity_var.set("120")
        for text in ["", "25", "25:", "a:b", "25:4, 45", "0:5"]:
            before = len(self.errors)
            self.page.blocks_var.set(text)
            self.page.run_demo()
            self.assertEqual(len(self.errors) - before, 1, text)

    def test_lcs_with_subjects_and_plans(self):
        first = self.make_subject()
        self.make_topics(first)
        second = database.add_subject("DBMS", "CSE301")
        database.add_topic(second, "Arrays", 20, "Low")  # one topic with the same name
        self.page.refresh()
        self.choose("lcs")
        self.page.source_var.set("Two of my subjects")
        self.page.subject_a_var.set("Data Structures")
        self.page.subject_b_var.set("DBMS")
        self.page.run_demo()
        self.assertIn("LCS length: 1", self.output())
        self.page.source_var.set("Two of my study plans")
        self.page.capacity_var.set("150")
        self.page.run_demo()
        self.assertIn("Plan sorted by deadline", self.output())

    def test_activity_selection_on_saved_sessions(self):
        subject_id = self.make_subject()
        self.make_topics(subject_id)
        planner = self.open_page("Generate Study Plan")
        planner.date_var.set(self.day(0))
        planner.start_var.set("09:00")
        planner.generate_plan()
        planner.save_button.invoke()
        self.page = self.open_page("Algorithm Analysis")
        self.choose("activity")
        self.page.source_var.set("My study data")
        self.page.run_demo()
        self.assertIn("Rejected (0)", self.output())

    def test_performance_test_of_every_algorithm(self):
        for spec in ALGORITHMS:
            with self.subTest(algorithm=spec["name"]):
                self.choose(spec["key"])
                self.page.run_performance()
                self.assertIn("PERFORMANCE TEST - " + spec["name"], self.output())
                self.assertNotIn("Running the timing test", self.output())

    def test_copy_output(self):
        self.choose("lcs")
        self.page.run_demo()
        self.page.copy_output()
        self.assertIn("LCS length: 4", self.page.clipboard_get())


# ======================================================================
# Settings page
# ======================================================================
class TestSettingsPage(GuiTestCase):
    def setUp(self):
        super().setUp()
        self.page = self.open_page("Settings")

    def test_database_information(self):
        self.assertEqual(self.page.path_var.get(), database.DB_PATH)
        self.assertTrue(self.page.stats_label.cget("text").endswith("0 session(s)"))

    def test_sample_data_updates_the_other_pages(self):
        self.page.load_sample()
        self.assertIn("5 subject(s) and 16 topic(s)", self.infos[-1])
        dashboard = self.open_page("Dashboard")
        self.assertEqual(self.card(dashboard.subjects_card)[0], "5")
        self.page.load_sample()
        self.assertIn("already there", self.infos[-1])

    def test_backup_clear_and_restore(self):
        self.page.load_sample()
        topics_page = self.open_page("Study Topics")
        self.assertEqual(len(self.rows(topics_page.tree)), 16)
        self.open_page("Settings")

        self.dialog["save"] = os.path.join(self.folder, "backup.db")
        self.page.backup()
        self.assertTrue(os.path.getsize(self.dialog["save"]) > 0)

        self.answers = [True, True]
        self.page.clear_all()
        self.assertEqual(database.get_topics(), [])
        self.assertEqual(self.rows(topics_page.tree), [])  # the opened page was updated too

        self.dialog["open"] = self.dialog["save"]
        self.page.restore()
        self.assertEqual(len(database.get_topics()), 16)
        self.assertEqual(len(self.rows(topics_page.tree)), 16)
        self.assertTrue(os.path.exists(database.DB_PATH + ".before_restore"))

    def test_cancelled_dialogs_do_nothing(self):
        self.page.backup()
        self.page.restore()
        self.assertEqual((self.errors, self.infos), ([], []))

    def test_restoring_a_wrong_file_is_refused(self):
        notes = os.path.join(self.folder, "notes.txt")
        with open(notes, "w") as handle:
            handle.write("hello")
        self.dialog["open"] = notes
        self.page.restore()
        self.assertIn("not a database backup", self.errors[-1])

    def test_delete_all_needs_two_yes_answers(self):
        self.page.load_sample()
        self.answers = [True, False]
        self.page.clear_all()
        self.assertEqual(len(database.get_all_subjects()), 5)
        self.answers = [False]
        self.page.clear_all()
        self.assertEqual(len(database.get_all_subjects()), 5)
        self.answers = [True, True]
        self.page.clear_all()
        self.assertEqual(database.get_all_subjects(), [])


# ======================================================================
# The whole application, start to finish
# ======================================================================
class TestWholeApplication(GuiTestCase):
    def test_a_student_uses_every_page(self):
        # 1. sample data from Settings
        settings = self.open_page("Settings")
        settings.load_sample()
        # 2. add one more topic by hand
        topics = self.open_page("Study Topics")
        topics.subject_var.set("Operating Systems")
        topics.name_var.set("File Systems")
        topics.duration_var.set("35")
        topics.priority_var.set("High")
        topics.deadline_var.set(self.day(1))
        topics.add_button.invoke()
        self.assertEqual(len(database.get_topics()), 17)
        # 3. plan two hours from 09:00 and save it for today
        planner = self.open_page("Generate Study Plan")
        planner.time_var.set("120")
        planner.start_var.set("09:00")
        planner.date_var.set(self.day(0))
        planner.generate_plan()
        chosen = [row[1] for row in self.rows(planner.plan_tree)]
        self.assertGreater(len(chosen), 0)
        planner.save_button.invoke()
        # 4. today's sessions are on the Dashboard
        dashboard = self.open_page("Dashboard")
        self.assertEqual(len(self.rows(dashboard.session_tree)), len(chosen))
        # 5. finish every session on the Schedule page
        schedule = self.open_page("Study Schedule")
        for item in schedule.tree.get_children():
            schedule.tree.selection_set(item)
            self.pump()
            schedule.toggle_button.invoke()
            self.pump()
        self.assertEqual(schedule.progress_row.text.cget("text").split(" sessions")[0],
                         str(len(chosen)) + " of " + str(len(chosen)))
        # 6. progress and dashboard agree
        progress = self.open_page("Progress Tracking")
        self.assertEqual(self.card(progress.completed_card)[0], str(len(chosen)))
        dashboard = self.open_page("Dashboard")
        self.assertEqual(self.card(dashboard.completed_card)[0], str(len(chosen)))
        # 7. the next plan only contains topics that are still pending
        planner = self.open_page("Generate Study Plan")
        self.assertTrue(set(chosen).isdisjoint(row[1] for row in self.rows(planner.plan_tree)))
        self.assertEqual(self.errors, [])

    def test_data_survives_closing_and_reopening_the_application(self):
        subject_id = self.make_subject()
        self.make_topics(subject_id)
        self.app.destroy()
        self.app = main.App()
        self.pump()
        topics = self.open_page("Study Topics")
        self.assertEqual(len(self.rows(topics.tree)), 5)
        subjects = self.open_page("Subjects")
        self.assertEqual(len(self.rows(subjects.tree)), 1)


if __name__ == "__main__":
    unittest.main()