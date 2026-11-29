"""
algorithm_page.py - the Algorithm Analysis page (Phase 5 / 6).

For each of the nine algorithms this page shows what problem it solves, its
input and output, a short explanation, its time and space complexity, and where
the application uses it. The "Live demonstration" tab runs the real algorithm
on sample data or on your own study data and prints the input, every step and
the output. A performance test times the algorithm on growing input sizes.
"""

import random
import time
import tkinter as tk
from tkinter import ttk

from database import DatabaseError
from algorithms.merge_sort import merge_sort_topics
from algorithms.insertion_sort import insertion_sort_topics
from algorithms.quick_sort import quick_sort_topics
from algorithms.heap_sort import heap_sort_topics
from algorithms.activity_selection import activity_selection, make_activity, minutes_to_time, time_to_minutes
from algorithms.fractional_knapsack import fractional_knapsack
from algorithms.zero_one_knapsack import zero_one_knapsack, topics_to_items
from algorithms.rod_cutting import rod_cutting
from algorithms.lcs import lcs, format_dp_table as format_lcs_table
from modules.schedule_manager import ScheduleManager
from modules.study_planner import StudyPlanner
from modules.subject_manager import SubjectManager
from modules.topic_manager import TopicManager, SORT_CRITERIA
from ui import styles

SAMPLE = "Sample data"
REAL = "My study data"
SAMPLE_BLOCKS = "Sample block table"
LCS_SAMPLE = "Sample lists"
LCS_SUBJECTS = "Two of my subjects"
LCS_PLANS = "Two of my study plans"

# ----------------------------------------------------------------------
# What the page explains about each algorithm
# ----------------------------------------------------------------------
ALGORITHMS = [
    {"key": "merge", "category": "Sorting algorithms", "name": "Merge Sort",
     "problem": "Sort study topics by deadline, priority, estimated duration or name.",
     "input": "A list of topics and the field to compare.",
     "output": "A new list with the same topics in sorted order (the original list is not changed).",
     "explanation": "Divide and conquer. Split the list into two halves, sort each half by calling "
                    "the same function again (recursion), then merge the two sorted halves by "
                    "repeatedly taking the smaller front item. A list with 0 or 1 items is already sorted.",
     "time": "Best: O(n log n)   |   Average: O(n log n)   |   Worst: O(n log n)",
     "space": "O(n) extra memory for the merged lists. Stable: equal items keep their order.",
     "used": "Sorting the Study Topics table, the tie-break order and the upcoming deadlines list, and "
             "sorting by finish time or ratio for Activity Selection and Fractional Knapsack."},
    {"key": "insertion", "category": "Sorting algorithms", "name": "Insertion Sort",
     "problem": "Sort a small list of study topics by priority or deadline.",
     "input": "A (small) list of topics and the field to compare.",
     "output": "A new list in sorted order.",
     "explanation": "Keep the left part of the list sorted. Take the next item, move every bigger item "
                    "one step to the right, and drop the item into the gap. Repeat until the end.",
     "time": "Best: O(n) (already sorted)   |   Average: O(n^2)   |   Worst: O(n^2)",
     "space": "O(1) extra memory (sorts inside one copy). Stable.",
     "used": "One of the four sorting choices on the Study Topics and Generate Study Plan pages. "
             "It is a good fit because a student's topic list is small."},
    {"key": "quick", "category": "Sorting algorithms", "name": "Quick Sort",
     "problem": "Sort study topics by estimated duration, priority or deadline.",
     "input": "A list of topics and the field to compare.",
     "output": "A new list in sorted order.",
     "explanation": "Pick a pivot (the median of the first, middle and last items). Partition the list so "
                    "smaller items are on the left and bigger items on the right: the pivot is now in its "
                    "final place. Repeat on the left part and the right part.",
     "time": "Best: O(n log n)   |   Average: O(n log n)   |   Worst: O(n^2)",
     "space": "O(log n) on average for the recursion stack. Not stable.",
     "used": "One of the four sorting choices on the Study Topics and Generate Study Plan pages."},
    {"key": "heap", "category": "Sorting algorithms", "name": "Heap Sort",
     "problem": "Sort topics by priority or estimated duration using a heap.",
     "input": "A list of topics and the field to compare.",
     "output": "A new list in sorted order.",
     "explanation": "Build a max-heap (every parent is at least as big as its children) so the biggest item "
                    "is first. Swap it to the end, shrink the heap by one, and repair the heap with "
                    "heapify. Repeat until the heap is empty.",
     "time": "Best: O(n log n)   |   Average: O(n log n)   |   Worst: O(n log n)",
     "space": "O(1) extra memory (in place). Not stable.",
     "used": "One of the four sorting choices on the Study Topics and Generate Study Plan pages."},
    {"key": "activity", "category": "Greedy algorithms", "name": "Activity Selection",
     "problem": "Choose the maximum number of study sessions that do not overlap.",
     "input": "Sessions that each have a start time and a finish time.",
     "output": "The selected (compatible) sessions and the rejected (overlapping) sessions, with a reason for each.",
     "explanation": "Greedy. Sort the sessions by finish time. Pick the first one. Then pick every session "
                    "that starts at or after the finish time of the last picked session. Finishing early "
                    "leaves the most room for the rest.",
     "time": "O(n log n) for sorting + O(n) for the selection = O(n log n)",
     "space": "O(n)",
     "used": "Generate Study Plan: when you give a start time, it checks that the placed sessions do not overlap.",
     "note": "It chooses between sessions that already have fixed times. It does not choose topics by priority; "
             "0/1 Knapsack does that."},
    {"key": "fractional", "category": "Greedy algorithms", "name": "Fractional Knapsack",
     "problem": "Show how limited study time is shared out when a task may be taken in part.",
     "input": "Items with a value (importance) and a weight (study time), and the available time.",
     "output": "Which items are taken fully, which one is taken in part (a fraction), and the total value.",
     "explanation": "Greedy. Work out value / time for each item and sort by this ratio, best first. Take whole "
                    "items while they fit. For the first item that does not fit, take only the fraction that "
                    "fits, then stop.",
     "time": "O(n log n) for sorting + O(n) for the selection = O(n log n)",
     "space": "O(n)",
     "used": "Only on this page, as a demonstration.",
     "note": "This is a fractional-resource-allocation demonstration. A fraction such as 0.83 only says that "
             "83% of a topic's TIME would fit. It does not mean a topic can be half-completed. The real plan "
             "uses 0/1 Knapsack."},
    {"key": "knapsack", "category": "Dynamic programming", "name": "0/1 Knapsack",
     "problem": "Select complete study topics that give the most importance within the available time.",
     "input": "Topics with a time (weight) and an importance (value), and the available minutes W.",
     "output": "The selected topics, the rejected topics with reasons, the total value and the time used.",
     "explanation": "Dynamic programming with a 2-D table. dp[i][w] is the best value using the first i topics "
                    "with w minutes. For each topic: skip it (dp[i-1][w]) or take it (dp[i-1][w-time] + value) "
                    "and keep the bigger. Walk back through the table to find which topics were taken. A topic "
                    "is taken completely or not at all.",
     "time": "O(n x W)  (n topics, W minutes)",
     "space": "O(n x W) for the table",
     "used": "Generate Study Plan: this is the algorithm that chooses the topics of your plan."},
    {"key": "rod", "category": "Dynamic programming", "name": "Rod Cutting",
     "problem": "Split the available study time into study blocks to get the largest total benefit.",
     "input": "The total study time T and a table of allowed block lengths with a benefit for each.",
     "output": "The best total benefit and the chosen blocks (for example 25 + 90). Left-over minutes are reported.",
     "explanation": "Dynamic programming. best[j] is the best benefit for j minutes: try every block length L "
                    "that fits and take best[j - L] + benefit(L); a minute may also stay unused. Remember the "
                    "last block for each j and walk back from T to rebuild the blocks.",
     "time": "O(T x m)  (m block lengths); O(T^2) when every length 1..T is allowed",
     "space": "O(T)",
     "used": "Only on this page, as a demonstration.",
     "note": "This is a study-time allocation simulation. It does not schedule your real topics."},
    {"key": "lcs", "category": "Dynamic programming", "name": "Longest Common Subsequence",
     "short": "Longest Common Subseq.",
     "problem": "Compare two ordered lists of study topics and find the longest sequence they share in the same order.",
     "input": "Two ordered lists of topic names (two subjects, or two study plans).",
     "output": "The length of the LCS and the common topics in order.",
     "explanation": "Dynamic programming with a 2-D table. dp[i][j] is the LCS length of the first i items of A "
                    "and the first j items of B. If the items match, take dp[i-1][j-1] + 1; otherwise take the "
                    "bigger of dp[i-1][j] and dp[i][j-1]. Walk back from the corner to rebuild the topics.",
     "time": "O(m x n)  (m and n are the list lengths)",
     "space": "O(m x n) for the table",
     "used": "Only on this page: compare the topic sequences of two subjects or two generated plans."},
]
SPEC_BY_KEY = {spec["key"]: spec for spec in ALGORITHMS}
SORT_FUNCTIONS = {"merge": merge_sort_topics, "insertion": insertion_sort_topics,
                  "quick": quick_sort_topics, "heap": heap_sort_topics}

SAMPLE_TOPICS = [
    {"topic_name": "Trees", "estimated_duration": 60, "priority": "High", "deadline": "2026-12-05"},
    {"topic_name": "Arrays", "estimated_duration": 30, "priority": "Low", "deadline": None},
    {"topic_name": "SQL", "estimated_duration": 45, "priority": "Medium", "deadline": "2026-12-01"},
    {"topic_name": "Graphs", "estimated_duration": 50, "priority": "High", "deadline": "2026-12-03"},
    {"topic_name": "Sorting", "estimated_duration": 40, "priority": "Medium", "deadline": "2026-12-10"},
    {"topic_name": "Normalization", "estimated_duration": 35, "priority": "Low", "deadline": "2026-11-28"},
]
SAMPLE_SESSIONS = [("Arrays", "09:00", "10:30"), ("Trees", "09:30", "10:00"), ("Graphs", "10:00", "11:00"),
                   ("SQL", "10:30", "12:00"), ("OS", "11:00", "11:30"), ("Networks", "11:30", "12:30")]
SAMPLE_BLOCK_TEXT = "25:4, 45:8, 60:11, 90:18"
LCS_SAMPLE_A = ["Introduction", "Arrays", "Linked Lists", "Trees", "Graphs"]
LCS_SAMPLE_B = ["Introduction", "Arrays", "Stacks", "Trees", "Graphs"]
MAX_STEP_LINES = 70


class Report:
    """Collects the lines of the demonstration text (each line has a style)."""

    def __init__(self):
        self.items = []

    def heading(self, text):
        if self.items:
            self.items.append(("text", ""))
        self.items.append(("heading", text))

    def line(self, text=""):
        self.items.append(("text", text))

    def muted(self, text):
        self.items.append(("muted", text))

    def good(self, text):
        self.items.append(("good", text))

    def steps(self, log):
        """Add the step-by-step lines of an algorithm (long logs are cut)."""
        for text in log[:MAX_STEP_LINES]:
            self.items.append(("text", text))
        if len(log) > MAX_STEP_LINES:
            self.items.append(("muted", "... " + str(len(log) - MAX_STEP_LINES)
                               + " more step line(s) not shown"))

    def text(self):
        return "\n".join(text for _, text in self.items)


def topic_line(number, topic):
    deadline = topic["deadline"] or "no deadline"
    return ("  " + str(number) + ". " + topic["topic_name"][:20].ljust(20) + str(topic["estimated_duration"]).rjust(4)
            + " min  " + topic["priority"].ljust(6) + "  " + deadline)


def nice_step(count, maximum):
    """A round step (1, 2, 5, 10 ...) so that count / step is at most `maximum`."""
    for step in (1, 2, 5, 10, 15, 20, 25, 30, 50, 60, 100, 120, 200, 300, 500):
        if count / step <= maximum:
            return step
    return 1000


def sampled_positions(total, step):
    """0, step, 2*step ... and always the last position `total`."""
    positions = list(range(0, total + 1, step))
    if positions[-1] != total:
        positions.append(total)
    return positions


def time_ms(function, repeats):
    """The fastest of `repeats` runs, in milliseconds."""
    best = None
    for _ in range(repeats):
        start = time.perf_counter()
        function()
        elapsed = (time.perf_counter() - start) * 1000
        if best is None or elapsed < best:
            best = elapsed
    return best


class AlgorithmPage(ttk.Frame):
    def __init__(self, parent, app):
        super().__init__(parent)
        self.app = app
        self.topics = TopicManager()
        self.subjects = SubjectManager()
        self.schedule = ScheduleManager()
        self.planner = StudyPlanner()
        self.current_key = None
        self.report = Report()
        self.fields = {}

        styles.PageHeader(self, "Algorithm Analysis",
                          "How each algorithm works, how fast it is, and a live demonstration "
                          "with your own data").pack(anchor="w")
        body = ttk.Frame(self)
        body.pack(fill="both", expand=True, pady=(14, 0))
        body.columnconfigure(1, weight=1)
        body.rowconfigure(0, weight=1)
        self._build_list(body)
        self._build_details(body)
        self._select("merge")

    # ------------------------------------------------------------------
    # Building the page
    # ------------------------------------------------------------------
    def _build_list(self, body):
        card = styles.Card(body)
        card.grid(row=0, column=0, sticky="ns", padx=(0, 14))
        self.tree = ttk.Treeview(card, show="tree", selectmode="browse", height=14)
        self.tree.pack(fill="y", expand=True, padx=1, pady=1)
        self.tree.column("#0", width=250)
        self.tree.tag_configure("category", font=styles.FONT_BOLD, foreground=styles.MUTED)
        categories = []
        for spec in ALGORITHMS:
            if spec["category"] not in categories:
                categories.append(spec["category"])
                self.tree.insert("", "end", iid="cat" + str(len(categories)), text=spec["category"],
                                 open=True, tags=("category",))
            self.tree.insert("cat" + str(categories.index(spec["category"]) + 1), "end",
                             iid=spec["key"], text="  " + spec.get("short", spec["name"]))
        self.tree.bind("<<TreeviewSelect>>", self._on_tree_select)

    def _build_details(self, body):
        self.notebook = ttk.Notebook(body)
        self.notebook.grid(row=0, column=1, sticky="nsew")

        # --- Tab 1: how it works ---
        overview_tab = ttk.Frame(self.notebook, padding=(0, 8, 0, 0))
        self.notebook.add(overview_tab, text="How it works")
        scroll = styles.ScrollableFrame(overview_tab)
        scroll.pack(fill="both", expand=True)
        card = styles.Card(scroll.body)
        card.pack(fill="x", padx=(0, 4))
        inner = ttk.Frame(card, style="Card.TFrame", padding=18)
        inner.pack(fill="x")
        inner.columnconfigure(1, weight=1)

        self.title_label = ttk.Label(inner, text="", style="Card.TLabel", font=styles.FONT_HEADING)
        self.title_label.grid(row=0, column=0, columnspan=2, sticky="w")
        self.category_label = ttk.Label(inner, text="", style="CardMuted.TLabel")
        self.category_label.grid(row=1, column=0, columnspan=2, sticky="w", pady=(0, 10))

        self.detail_labels = {}
        self.detail_titles = {}
        fields = [("problem", "Problem it solves"), ("input", "Input data"), ("output", "Output result"),
                  ("explanation", "How it works"), ("time", "Time complexity"),
                  ("space", "Space complexity"), ("used", "Used in this application"), ("note", "Important")]
        for row, (key, title) in enumerate(fields, start=2):
            title_label = ttk.Label(inner, text=title, style="Card.TLabel", font=styles.FONT_BOLD)
            title_label.grid(row=row, column=0, sticky="nw", padx=(0, 16), pady=5)
            value = ttk.Label(inner, text="", style="Card.TLabel", justify="left", wraplength=480)
            value.grid(row=row, column=1, sticky="nw", pady=5)
            self.detail_titles[key] = title_label
            self.detail_labels[key] = value
        inner.bind("<Configure>", lambda e: self._wrap_details(e.width))

        # --- Tab 2: live demonstration ---
        demo_tab = ttk.Frame(self.notebook, padding=(0, 8, 0, 0))
        self.notebook.add(demo_tab, text="Live demonstration")
        self._build_demo(demo_tab)

    def _wrap_details(self, width):
        wrap = max(260, width - 250)
        for label in self.detail_labels.values():
            label.config(wraplength=wrap)

    def _build_demo(self, tab):
        options_card = styles.Card(tab)
        options_card.pack(fill="x")
        self.options = ttk.Frame(options_card, style="Card.TFrame", padding=(14, 10))
        self.options.pack(fill="x")

        self.source_var = tk.StringVar(value=SAMPLE)
        self.criterion_var = tk.StringVar(value="Deadline")
        self.capacity_var = tk.StringVar(value="120")
        self.blocks_var = tk.StringVar(value=SAMPLE_BLOCK_TEXT)
        self.date_var = tk.StringVar()
        self.subject_a_var = tk.StringVar()
        self.subject_b_var = tk.StringVar()

        self.source_combo = self._field("source", "Data", ttk.Combobox, self.source_var, width=21,
                                        state="readonly")
        self.source_combo.bind("<<ComboboxSelected>>", lambda e: self._layout_fields())
        self._field("criterion", "Sort by", ttk.Combobox, self.criterion_var, width=10,
                    state="readonly", values=list(SORT_CRITERIA))
        self._field("capacity", "Available minutes", ttk.Entry, self.capacity_var, width=7)
        self._field("blocks", "Blocks length:benefit", ttk.Entry, self.blocks_var, width=26)
        self.date_combo = self._field("date", "Session date", ttk.Combobox, self.date_var, width=12)
        self.subject_a_combo = self._field("subject_a", "Subject A", ttk.Combobox, self.subject_a_var,
                                           width=18, state="readonly")
        self.subject_b_combo = self._field("subject_b", "Subject B", ttk.Combobox, self.subject_b_var,
                                           width=18, state="readonly")

        buttons = ttk.Frame(tab)
        buttons.pack(fill="x", pady=(10, 8))
        ttk.Button(buttons, text="Run Demonstration", style="Primary.TButton",
                   command=self.run_demo).pack(side="left", padx=(0, 8))
        ttk.Button(buttons, text="Performance test", command=self.run_performance).pack(side="left", padx=(0, 8))
        ttk.Button(buttons, text="Copy output", command=self.copy_output).pack(side="left")

        holder = styles.Card(tab)
        holder.pack(fill="both", expand=True)
        scrollbar = ttk.Scrollbar(holder, orient="vertical")
        self.output_text = tk.Text(holder, wrap="none", font=styles.FONT_MONO, bg="white", relief="flat",
                                   padx=14, pady=10, height=10, yscrollcommand=scrollbar.set,
                                   cursor="arrow")
        horizontal = ttk.Scrollbar(holder, orient="horizontal", command=self.output_text.xview)
        self.output_text.configure(xscrollcommand=horizontal.set)
        scrollbar.config(command=self.output_text.yview)
        scrollbar.pack(side="right", fill="y")
        horizontal.pack(side="bottom", fill="x")
        self.output_text.pack(side="left", fill="both", expand=True)
        self.output_text.tag_configure("heading", font=(styles.FONT_FAMILY, 10, "bold"),
                                       foreground=styles.PRIMARY_DARK)
        self.output_text.tag_configure("muted", foreground=styles.MUTED)
        self.output_text.tag_configure("good", foreground=styles.SUCCESS_DARK)
        self.output_text.tag_configure("text", foreground=styles.TEXT)

    def _field(self, name, label, widget_class, variable, width, **options):
        """One labelled input in the options box. It is shown only when it is needed."""
        frame = ttk.Frame(self.options, style="Card.TFrame")
        ttk.Label(frame, text=label, style="CardMuted.TLabel").pack(anchor="w")
        widget = widget_class(frame, textvariable=variable, width=width, **options)
        widget.pack(anchor="w", pady=(2, 0))
        self.fields[name] = frame
        return widget

    # ------------------------------------------------------------------
    # Choosing an algorithm
    # ------------------------------------------------------------------
    def refresh(self):
        """Called every time the page is opened: reload the lists that depend on your data."""
        names = [s["subject_name"] for s in self.subjects.list_subjects()]
        self.subject_a_combo.config(values=names)
        self.subject_b_combo.config(values=names)
        if self.subject_a_var.get() not in names:
            self.subject_a_var.set(names[0] if names else "")
        if self.subject_b_var.get() not in names:
            self.subject_b_var.set(names[1] if len(names) > 1 else (names[0] if names else ""))

        dates = self.schedule.list_session_dates()
        self.date_combo.config(values=dates)
        if dates and self.date_var.get() not in dates:
            self.date_var.set(dates[0])

    def _on_tree_select(self, event=None):
        selection = self.tree.selection()
        if not selection:
            return
        item = selection[0]
        if item in SPEC_BY_KEY:
            self._select(item, from_tree=True)
        else:  # a category was clicked: go back to the algorithm that was open
            self.tree.selection_set(self.current_key)

    def _select(self, key, from_tree=False):
        spec = SPEC_BY_KEY[key]
        self.current_key = key
        if not from_tree:
            self.tree.selection_set(key)

        self.title_label.config(text=spec["name"])
        self.category_label.config(text=spec["category"])
        for field, label in self.detail_labels.items():
            text = spec.get(field, "")
            label.config(text=text)
            if text:
                label.grid()
                self.detail_titles[field].grid()
            else:
                label.grid_remove()
                self.detail_titles[field].grid_remove()

        # Which data sources this algorithm can use
        if key == "rod":
            sources = [SAMPLE_BLOCKS]
        elif key == "lcs":
            sources = [LCS_SAMPLE, LCS_SUBJECTS, LCS_PLANS]
        else:
            sources = [SAMPLE, REAL]
        self.source_combo.config(values=sources)
        if self.source_var.get() not in sources:
            self.source_var.set(sources[0])
        self._layout_fields()

        self.report = Report()
        self.report.muted("Click 'Run Demonstration' to run " + spec["name"] + " and see its input, "
                          "steps and output.")
        self.report.muted("Click 'Performance test' to time it on growing input sizes.")
        self._show_report()

    def _layout_fields(self):
        """Show only the inputs this algorithm and data source need."""
        key = self.current_key
        source = self.source_var.get()
        wanted = ["source"]
        if key in SORT_FUNCTIONS:
            wanted.append("criterion")
        elif key == "activity" and source == REAL:
            wanted.append("date")
        elif key in ("fractional", "knapsack"):
            wanted.append("capacity")
        elif key == "rod":
            wanted += ["blocks", "capacity"]
        elif key == "lcs":
            if source == LCS_SUBJECTS:
                wanted += ["subject_a", "subject_b"]
            elif source == LCS_PLANS:
                wanted.append("capacity")

        for frame in self.fields.values():
            frame.grid_forget()
        for index, name in enumerate(wanted):
            self.fields[name].grid(row=index // 3, column=index % 3, sticky="w", padx=(0, 18), pady=3)

    # ------------------------------------------------------------------
    # Showing the demonstration text
    # ------------------------------------------------------------------
    def _show_report(self):
        text = self.output_text
        text.config(state="normal")
        text.delete("1.0", "end")
        for kind, line in self.report.items:
            text.insert("end", line + "\n", kind)
        text.config(state="disabled")
        text.yview_moveto(0)

    def copy_output(self):
        self.clipboard_clear()
        self.clipboard_append(self.report.text())
        styles.show_info("The demonstration text was copied to the clipboard.")

    def run_demo(self):
        try:
            self.report = self._build_demo_report(self.current_key)
        except (DatabaseError, ValueError) as error:
            styles.show_error(error)
            return
        self._show_report()
        self.notebook.select(1)

    def run_performance(self):
        self.report = Report()
        self.report.muted("Running the timing test, please wait...")
        self._show_report()
        self.update_idletasks()
        self.report = self._build_performance_report(self.current_key)
        self._show_report()
        self.notebook.select(1)

    # ------------------------------------------------------------------
    # Data for the demonstrations
    # ------------------------------------------------------------------
    def _topics(self, source):
        if source == SAMPLE:
            return [dict(topic) for topic in SAMPLE_TOPICS]
        topics = self.topics.list_topics(status="Pending")
        if not topics:
            raise DatabaseError("You have no pending topics yet.\nAdd some on the Study Topics page, "
                                "or choose 'Sample data'.")
        return topics

    def _minutes(self):
        return self.planner.parse_available_time(self.capacity_var.get(), "minutes")

    def _item_lines(self, report, items, with_ratio=False):
        for number, item in enumerate(items, start=1):
            text = ("  " + str(number) + ". " + item["name"][:20].ljust(20) + " value " + str(item["value"])
                    + "   time " + str(item["weight"]).rjust(3) + " min")
            if with_ratio:
                text += "   value/time " + str(round(item["value"] / item["weight"], 4))
            report.line(text)

    # ------------------------------------------------------------------
    # The nine demonstrations
    # ------------------------------------------------------------------
    def _build_demo_report(self, key):
        if key in SORT_FUNCTIONS:
            return self._demo_sort(key)
        return getattr(self, "_demo_" + key)()

    def _demo_sort(self, key):
        spec = SPEC_BY_KEY[key]
        topics = self._topics(self.source_var.get())
        criterion_label = self.criterion_var.get()
        log = []
        result = SORT_FUNCTIONS[key](topics, SORT_CRITERIA[criterion_label], log)

        report = Report()
        report.heading("INPUT - before sorting (" + str(len(topics)) + " topics)")
        for number, topic in enumerate(topics, start=1):
            report.line(topic_line(number, topic))
        report.muted("Sort by " + criterion_label.lower() + " using " + spec["name"])
        report.heading("STEP BY STEP")
        report.steps(log)
        report.heading("OUTPUT - after sorting")
        for number, topic in enumerate(result, start=1):
            report.line(topic_line(number, topic))
        report.good("Sorted " + str(len(result)) + " topics by " + criterion_label.lower() + ".")
        if criterion_label == "Priority":
            report.muted("High priority comes first. Topics without a deadline go last when sorting by deadline.")
        return report

    def _demo_activity(self):
        source = self.source_var.get()
        if source == SAMPLE:
            activities = [make_activity(*session) for session in SAMPLE_SESSIONS]
        else:
            date_text = self.date_var.get().strip()
            if not date_text:
                raise DatabaseError("Choose a session date. Save a plan on the Generate Study Plan page first.")
            sessions = self.schedule.get_daily_sessions(date_text)
            activities = [{"name": s["topic_name"], "start": time_to_minutes(s["start_time"]),
                           "finish": time_to_minutes(s["end_time"])}
                          for s in sessions if s["start_time"] and s["end_time"]]
            if not activities:
                raise DatabaseError("There are no saved sessions with clock times on " + date_text
                                    + ".\nSave a plan with a start time, or choose 'Sample data'.")

        log = []
        selected, rejected = activity_selection(activities, log=log)
        report = Report()
        report.heading("INPUT - " + str(len(activities)) + " sessions (start - finish)")
        for activity in activities:
            report.line("  " + activity["name"][:20].ljust(20) + minutes_to_time(activity["start"]) + " - "
                        + minutes_to_time(activity["finish"]))
        report.heading("STEP BY STEP (sorted by finish time, then greedy choice)")
        report.steps(log)
        report.heading("OUTPUT")
        report.line("Selected (" + str(len(selected)) + "):")
        for item in selected:
            report.line("  + " + item["name"] + "  " + minutes_to_time(item["start"]) + "-"
                        + minutes_to_time(item["finish"]) + "  " + item["reason"])
        report.line("Rejected (" + str(len(rejected)) + "):")
        for item in rejected:
            report.line("  - " + item["name"] + "  " + minutes_to_time(item["start"]) + "-"
                        + minutes_to_time(item["finish"]) + "  " + item["reason"])
        report.good("Maximum number of non-overlapping sessions: " + str(len(selected)))
        if source == REAL:
            report.muted("Saved sessions never overlap (the planner prevents it), so normally all are selected.")
        return report

    def _demo_fractional(self):
        items = topics_to_items(self._topics(self.source_var.get()))
        capacity = self._minutes()
        log = []
        result = fractional_knapsack(items, capacity, log)

        report = Report()
        report.heading("INPUT - " + str(len(items)) + " items, available time " + str(capacity) + " min")
        self._item_lines(report, items, with_ratio=True)
        report.muted("Value = importance (High 5, Medium 3, Low 1). Weight = study time.")
        report.heading("STEP BY STEP")
        report.steps(log)
        report.heading("OUTPUT")
        for item in result["selected"]:
            kind = "whole" if item["fraction"] >= 1 else "PART (" + str(round(item["fraction"], 4)) + ")"
            report.line("  " + item["name"][:20].ljust(20) + kind.ljust(14) + "time " + str(item["taken_weight"])
                        + " min   value " + str(round(item["taken_value"], 2)))
        for item in result["rejected"]:
            report.line("  " + item["name"][:20].ljust(20) + "not taken")
        report.good("Total value " + str(round(result["total_value"], 2)) + ", time used "
                    + str(result["total_weight"]) + " of " + str(capacity) + " min")
        whole = zero_one_knapsack(items, capacity)
        report.heading("COMPARE WITH 0/1 KNAPSACK (whole topics only)")
        report.line("0/1 Knapsack total value: " + str(whole["total_value"]) + "   (fractional: "
                    + str(round(result["total_value"], 2)) + ")")
        report.muted("The fractional value is never lower. It shows the best case if time could be split. "
                     "A real topic cannot be half-completed, so the plan uses 0/1 Knapsack.")
        return report

    def _dp_table_text(self, items, table, capacity):
        """The DP table with columns every `step` minutes (the full table can be very wide)."""
        step = nice_step(capacity, 12)
        columns = sampled_positions(capacity, step)
        width = max(4, len(str(table[-1][capacity])) + 2)
        lines = ["minutes".ljust(18) + "".join(str(w).rjust(width) for w in columns)]
        names = ["(no topics)"] + [item["name"] for item in items]
        for index, row in enumerate(table):
            lines.append(names[index][:17].ljust(18) + "".join(str(row[w]).rjust(width) for w in columns))
        if step > 1:
            lines.append("(showing every " + str(step) + " minutes; the real table has "
                         + str(capacity + 1) + " columns)")
        return lines

    def _demo_knapsack(self):
        items = topics_to_items(self._topics(self.source_var.get()))
        capacity = self._minutes()
        log = []
        result = zero_one_knapsack(items, capacity, log)

        report = Report()
        report.heading("INPUT - " + str(len(items)) + " topics, available time W = " + str(capacity) + " min")
        self._item_lines(report, items)
        report.heading("DP TABLE  dp[i][w] = best value with the first i topics and w minutes")
        for line in self._dp_table_text(items, result["table"], capacity):
            report.line(line)
        report.heading("STEP BY STEP")
        report.steps(log)
        report.heading("OUTPUT")
        report.line("Selected topics (taken completely):")
        for item in result["selected"]:
            report.line("  + " + item["name"][:20].ljust(20) + str(item["weight"]).rjust(4) + " min   value "
                        + str(item["value"]))
        report.line("Rejected topics:")
        for item in result["rejected"]:
            report.line("  - " + item["name"][:20].ljust(20) + str(item["weight"]).rjust(4) + " min   "
                        + item["reason"])
        report.good("Total value " + str(result["total_value"]) + ", time used " + str(result["total_weight"])
                    + " of " + str(capacity) + " min, remaining " + str(result["remaining"]) + " min")
        cells = (len(items) + 1) * (capacity + 1)
        report.muted("Table size: " + str(len(items) + 1) + " rows x " + str(capacity + 1) + " columns = "
                     + str(cells) + " cells, so time and space are O(n x W).")
        return report

    def _parse_blocks(self):
        """'25:4, 45:8' -> {25: 4, 45: 8}"""
        blocks = {}
        for part in self.blocks_var.get().split(","):
            part = part.strip()
            if not part:
                continue
            pieces = part.split(":")
            if len(pieces) != 2 or not pieces[0].strip().isdigit() or not pieces[1].strip().isdigit():
                raise ValueError("Blocks must look like 25:4, 45:8 (length in minutes : benefit).")
            blocks[int(pieces[0])] = int(pieces[1])
        if not blocks:
            raise ValueError("Enter at least one block, for example 25:4, 45:8")
        return blocks

    def _demo_rod(self):
        blocks = self._parse_blocks()
        total = self._minutes()
        log = []
        result = rod_cutting(total, blocks, log)

        report = Report()
        report.heading("INPUT - total study time T = " + str(total) + " min")
        for length in sorted(blocks):
            report.line("  block of " + str(length).rjust(3) + " min  -> benefit " + str(blocks[length]))
        report.heading("DP ARRAY  best[j] = best benefit for j minutes")
        step = nice_step(total, 30)
        report.line("minutes   best   last block")
        for j in sampled_positions(total, step):
            last = "-" if j == 0 else ("unused" if result["last_block"][j] == 0 else str(result["last_block"][j]))
            report.line(str(j).rjust(7) + str(result["best"][j]).rjust(7) + "   " + last)
        if step > 1:
            report.muted("(showing every " + str(step) + " minutes)")
        report.heading("STEP BY STEP (backtracking from T)")
        report.steps([line for line in log if line.startswith("Backtrack")] or ["No block fits."])
        report.heading("OUTPUT")
        if result["blocks"]:
            report.line("Chosen blocks: " + " + ".join(str(b) for b in result["blocks"])
                        + "  =  " + str(result["used"]) + " min")
        else:
            report.line("No block fits into " + str(total) + " minutes.")
        report.good("Maximum total benefit " + str(result["total_value"]) + ", unused time "
                    + str(result["unused"]) + " min")
        report.muted("This is a time-allocation simulation. It does not schedule your real topics.")
        return report

    def _lcs_inputs(self):
        """Returns (title A, list A, title B, list B, extra note) for the chosen source."""
        source = self.source_var.get()
        if source == LCS_SAMPLE:
            return "List A", LCS_SAMPLE_A, "List B", LCS_SAMPLE_B, ""
        if source == LCS_SUBJECTS:
            lists = []
            titles = []
            for variable in (self.subject_a_var, self.subject_b_var):
                subject = [s for s in self.subjects.list_subjects() if s["subject_name"] == variable.get()]
                if not subject:
                    raise DatabaseError("Choose two subjects. Add subjects and topics first.")
                names = [t["topic_name"] for t in self.topics.list_topics(subject_id=subject[0]["subject_id"])]
                if not names:
                    raise DatabaseError("The subject '" + variable.get() + "' has no topics yet.")
                lists.append(names)
                titles.append(variable.get())
            return titles[0], lists[0], titles[1], lists[1], \
                "Topics are listed in the order they were added. Different subjects usually share few topics."
        minutes = self._minutes()
        plans = []
        for criterion in ("Deadline", "Priority"):
            plan = self.planner.generate_plan(minutes, sort_by=criterion)
            if not plan["selected"]:
                raise DatabaseError("There is no plan to compare: no pending topic fits into "
                                    + str(minutes) + " minutes.")
            plans.append([t["topic_name"] for t in plan["selected"]])
        return ("Plan sorted by deadline", plans[0], "Plan sorted by priority", plans[1],
                "Both plans choose the same topics (0/1 Knapsack); only their study order differs.")

    def _demo_lcs(self):
        title_a, list_a, title_b, list_b, note = self._lcs_inputs()
        log = []
        result = lcs(list_a, list_b, log)

        report = Report()
        report.heading("INPUT")
        report.line(title_a + ": " + ", ".join(list_a))
        report.line(title_b + ": " + ", ".join(list_b))
        report.heading("DP TABLE  dp[i][j] = LCS length of the first i of A and the first j of B")
        if len(list_a) <= 12 and len(list_b) <= 12:
            for line in format_lcs_table(list_a, list_b, result["table"]).split("\n"):
                report.line(line)
        else:
            report.muted("The table is " + str(len(list_a) + 1) + " x " + str(len(list_b) + 1)
                         + " (too big to print).")
        report.heading("STEP BY STEP (backtracking)")
        report.steps(log)
        report.heading("OUTPUT")
        report.good("LCS length: " + str(result["length"]))
        report.line("Common topics in order: " + (", ".join(result["common"]) if result["common"] else "(none)"))
        longest = max(len(list_a), len(list_b))
        report.line("Similarity of the two orders: " + str(round(result["length"] * 100 / longest, 1)) + "%")
        if note:
            report.muted(note)
        return report

    # ------------------------------------------------------------------
    # Performance tests
    # ------------------------------------------------------------------
    def _random_topics(self, count, generator):
        return [{"topic_name": "t" + str(i), "estimated_duration": generator.randint(10, 120),
                 "priority": generator.choice(["High", "Medium", "Low"]),
                 "deadline": "2026-%02d-%02d" % (generator.randint(1, 12), generator.randint(1, 28))}
                for i in range(count)]

    def _scaling_lines(self, report, rows, label):
        """rows: list of (size label, milliseconds). Adds a small table with the growth factor."""
        report.line(label.ljust(24) + "time (ms)".rjust(12) + "growth".rjust(10))
        previous = None
        for name, milliseconds in rows:
            growth = "-" if previous in (None, 0) else "x" + str(round(milliseconds / previous, 1))
            report.line(name.ljust(24) + ("%.3f" % milliseconds).rjust(12) + growth.rjust(10))
            previous = milliseconds

    def _build_performance_report(self, key):
        spec = SPEC_BY_KEY[key]
        generator = random.Random(1)
        report = Report()
        report.heading("PERFORMANCE TEST - " + spec["name"])
        report.muted("Each size is timed on random data (fastest of a few runs). Times depend on your computer; "
                     "look at how fast they GROW.")

        if key in SORT_FUNCTIONS:
            self._performance_sorting(report, generator)
        elif key == "activity":
            rows = []
            for n in (200, 1000, 5000):
                acts = []
                for i in range(n):
                    start = generator.randint(0, 1380)
                    acts.append({"name": str(i), "start": start, "finish": start + generator.randint(5, 55)})
                rows.append(("n = " + str(n), time_ms(lambda: activity_selection(acts), 3)))
            report.heading("TIMES")
            self._scaling_lines(report, rows, "sessions")
            report.muted("Expected: O(n log n). When n grows 5x the time grows a little more than 5x.")
        elif key == "fractional":
            rows = []
            for n in (200, 1000, 5000):
                items = [{"name": str(i), "value": generator.randint(1, 9), "weight": generator.randint(5, 90)}
                         for i in range(n)]
                rows.append(("n = " + str(n), time_ms(lambda: fractional_knapsack(items, n * 10), 3)))
            report.heading("TIMES")
            self._scaling_lines(report, rows, "items")
            report.muted("Expected: O(n log n) (the sorting dominates).")
        elif key == "knapsack":
            rows = []
            for n, capacity in ((20, 200), (40, 400), (80, 800)):
                items = [{"name": str(i), "value": generator.randint(1, 9), "weight": generator.randint(5, 90)}
                         for i in range(n)]
                rows.append(("n=" + str(n) + ", W=" + str(capacity), time_ms(lambda: zero_one_knapsack(items, capacity), 2)))
            report.heading("TIMES")
            self._scaling_lines(report, rows, "topics, minutes")
            report.muted("Expected: O(n x W). Doubling both n and W makes the table 4x bigger, so the time "
                         "grows about 4x each row.")
        elif key == "rod":
            blocks = {25: 4, 45: 8, 60: 11, 90: 18}
            rows = []
            for total in (250, 500, 1000, 2000):
                rows.append(("T = " + str(total), time_ms(lambda: rod_cutting(total, blocks), 3)))
            report.heading("TIMES")
            self._scaling_lines(report, rows, "total time")
            report.muted("Expected: O(T x m) with 4 block lengths, so doubling T roughly doubles the time. "
                         "With every length 1..T allowed it would be O(T^2).")
        else:  # lcs
            rows = []
            for n in (50, 100, 200):
                list_a = ["t" + str(generator.randint(1, 30)) for _ in range(n)]
                list_b = ["t" + str(generator.randint(1, 30)) for _ in range(n)]
                rows.append(("lists of " + str(n), time_ms(lambda: lcs(list_a, list_b), 2)))
            report.heading("TIMES")
            self._scaling_lines(report, rows, "list length")
            report.muted("Expected: O(m x n). Doubling both lists makes the table 4x bigger, so the time grows about 4x.")
        return report

    def _performance_sorting(self, report, generator):
        """All four sorting algorithms side by side (so O(n log n) and O(n^2) can be compared)."""
        cases = []
        for n in (100, 400, 1600):
            cases.append(("random, n = " + str(n), self._random_topics(n, generator), "duration"))
        sorted_topics = merge_sort_topics(self._random_topics(1600, generator), "duration")
        cases.append(("already sorted, n = 1600", sorted_topics, "duration"))
        cases.append(("reversed, n = 1600", list(reversed(sorted_topics)), "duration"))

        names = [("merge", "Merge"), ("insertion", "Insertion"), ("quick", "Quick"), ("heap", "Heap")]
        report.heading("TIMES IN MILLISECONDS (sorting topics by duration)")
        report.line("input".ljust(26) + "".join(label.rjust(12) for _, label in names))
        for label, topics, criterion in cases:
            repeats = 3 if len(topics) <= 400 else 1
            cells = []
            for key, _ in names:
                cells.append(("%.2f" % time_ms(lambda: SORT_FUNCTIONS[key](topics, criterion), repeats)).rjust(12))
            report.line(label.ljust(26) + "".join(cells))
        report.muted("Read the table: when n grows 4x (100 -> 400 -> 1600), Merge, Quick and Heap Sort grow a "
                     "little more than 4x (O(n log n)), but Insertion Sort grows about 16x (O(n^2)).")
        report.muted("On an already sorted list Insertion Sort is very fast (best case O(n)); on a reversed list "
                     "it is slowest (worst case O(n^2)).")