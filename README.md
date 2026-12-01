# Smart Study Planner & Time Optimizer

A desktop application that helps a student organise subjects and study topics, choose the best topics
for the time available, schedule study sessions and track progress. It was built for an **Algorithm Lab**
course: nine algorithms are implemented by hand and used in real features, and the application can
demonstrate each of them live.

Everything is stored in a local SQLite file. **No internet connection is needed.**

---

## Features

| Page | What you can do |
|---|---|
| **Dashboard** | See subjects, topics, completed and pending counts, estimated study hours, overall progress, the nearest deadlines (overdue ones in red) and today's sessions. Updates itself whenever data changes. |
| **Subjects** | Add, edit, delete and search subjects (name, optional course code and description). Duplicate names and codes are refused. |
| **Study Topics** | Add, edit, delete, search and filter topics (by subject, priority, status). Mark them completed or pending. Sort by deadline, priority, duration or name with any of four sorting algorithms. |
| **Generate Study Plan** | Enter the time you have. The planner chooses complete topics that give the most total importance, shows the study order, what was left out and why, and explains which algorithm did what. Optional start time gives clock times without overlaps. Save the plan to a date. |
| **Study Schedule** | View saved sessions by day, all pending, or all. Mark sessions completed, delete them, spot overlaps. |
| **Progress Tracking** | Completed and pending topics, completion percentage, ring chart, a progress bar per subject, study time done. |
| **Algorithm Analysis** | For each of the nine algorithms: problem, input, output, explanation, time and space complexity, a live step-by-step demonstration on sample data or your own data, and a performance test. |
| **Settings** | Database location and size, backup and restore, sample data for demonstrations, clear data. |

---

## The nine algorithms (all written by hand, no built-in sort or search)

| # | Algorithm | Type | Used for | Time | Space |
|---|---|---|---|---|---|
| 1 | Merge Sort | Sorting | Sorting topics, tie-breaks, deadlines list | O(n log n) | O(n) |
| 2 | Insertion Sort | Sorting | Sorting small topic lists | best O(n), average/worst O(n²) | O(1) |
| 3 | Quick Sort | Sorting | Sorting topics (median-of-three pivot) | best/average O(n log n), worst O(n²) | O(log n) average |
| 4 | Heap Sort | Sorting | Sorting topics with a max-heap | O(n log n) | O(1) |
| 5 | Activity Selection | Greedy | Checking that planned sessions do not overlap | O(n log n) | O(n) |
| 6 | Fractional Knapsack | Greedy | Demonstration of fractional time allocation | O(n log n) | O(n) |
| 7 | 0/1 Knapsack | Dynamic programming | **Choosing the topics of your plan** | O(n x W) | O(n x W) |
| 8 | Rod Cutting | Dynamic programming | Demonstration: splitting time into study blocks | O(T x m); O(T²) if all lengths are allowed | O(T) |
| 9 | Longest Common Subsequence | Dynamic programming | Comparing two topic orders (subjects or plans) | O(m x n) | O(m x n) |

Two honest notes: Fractional Knapsack and Rod Cutting are *demonstrations*. A topic can never be
half-completed, so the real plan uses 0/1 Knapsack, and Rod Cutting does not schedule real topics.
Activity Selection chooses between sessions that already have fixed times; it does not choose topics.

### How a plan is made

1. Load all **pending** topics from the database.
2. Give every topic an importance value: `priority points + deadline bonus`.
   Priority points: High 5, Medium 3, Low 1. Deadline bonus: due today or overdue +3, within 3 days +2,
   within 7 days +1, later or none +0. (The bonus can be switched off.)
3. Sort the topics with the algorithm and column you choose.
4. **0/1 Knapsack** picks complete topics with the largest total importance that fit in the available time.
   A topic's allocated time always equals its estimated time; nothing is silently shortened or split.
5. If you give a start time, the chosen topics are placed one after another (skipping busy slots) and
   **Activity Selection** confirms that no two sessions overlap. Without a start time, no clock times are invented.

---

## Requirements

* **Python 3.9 or newer** (developed and tested with Python 3.12)
* **Tkinter** (included with the normal Python installer)
* **No packages to install.** The program uses only Python's standard library.

---

## Installation and running in VS Code

1. **Install Python** from https://www.python.org/downloads/ . On Windows, tick **"Add python.exe to PATH"**
   on the first screen of the installer. Check it works:
   ```
   python --version
   python -m tkinter
   ```
   The second command should open a small window titled "tk". Close it.
2. **Open the project in VS Code:** *File > Open Folder...* and choose the `Smart_Study_Planner` folder.
   Install the **Python** extension (by Microsoft) if VS Code offers it.
3. **Open the terminal** inside VS Code with `` Ctrl+` ``.
4. **(Optional) create a virtual environment** and install the requirements. This is good practice,
   although the program needs nothing extra:
   ```
   python -m venv venv
   venv\Scripts\activate            (Windows)
   source venv/bin/activate         (macOS / Linux)
   pip install -r requirements.txt
   ```
5. **Run the application** from the project folder:
   ```
   python main.py
   ```
   The first run creates `study_planner.db` next to `main.py`. Your data stays in this file after you close the program.

**Always run commands from the project folder** (the one that contains `main.py`), not from inside a sub-folder.

### Try it in five minutes

1. Open **Settings** and click **Load sample data** (5 subjects, 16 topics).
2. Open the **Dashboard** to see the numbers and the deadlines (one topic is already overdue).
3. Open **Generate Study Plan**, keep 120 minutes, type `09:00` as the start time, click **Generate Plan**, then **Save to Schedule**.
4. Open **Study Schedule**, select a session and click **Mark Completed**.
5. Open **Progress Tracking** and the **Dashboard** to see the progress change.
6. Open **Algorithm Analysis**, choose **0/1 Knapsack**, click **Live demonstration** and **Run Demonstration**.

### Keyboard shortcuts

* `Ctrl+1` ... `Ctrl+7`: open the first seven pages (Dashboard to Algorithm Analysis)
* `Enter`: add or save (in the Subjects and Topics forms), `Esc`: clear the form

---

## Running the tests

From the project folder:

```
python -m unittest tests.test_database tests.test_algorithms tests.test_modules tests.test_settings_manager tests.test_gui
```

Expected result: **221 tests, OK**.

| File | Tests | What it checks |
|---|---|---|
| `tests/test_database.py` | 18 | tables, constraints, foreign keys, validation, persistence |
| `tests/test_algorithms.py` | 63 | all nine algorithms: empty, single, duplicates, sorted, reversed, random (against brute force) |
| `tests/test_modules.py` | 65 | the five backend modules, the plan generator, schedule overlaps, progress numbers |
| `tests/test_settings_manager.py` | 13 | backup, restore, sample data, clearing |
| `tests/test_gui.py` | 62 | the real window: every page, buttons, errors, and a whole "student uses the app" run |

The tests use temporary databases, so your own `study_planner.db` is never touched. The window tests need a
screen and skip themselves automatically if there is none.

---

## Project structure

```
Smart_Study_Planner/
|-- main.py                  starts the application (window, sidebar, page switching)
|-- database.py              all SQLite code (tables, queries, validation)
|-- requirements.txt
|-- README.md
|-- study_planner.db         created on first run
|
|-- algorithms/              the nine algorithms, written by hand
|   |-- merge_sort.py   insertion_sort.py   quick_sort.py   heap_sort.py
|   |-- activity_selection.py   fractional_knapsack.py   zero_one_knapsack.py
|   |-- rod_cutting.py   lcs.py
|
|-- modules/                 business logic (no windows, no SQL)
|   |-- subject_manager.py   topic_manager.py   study_planner.py
|   |-- schedule_manager.py  progress_tracker.py   settings_manager.py
|
|-- ui/                      the Tkinter pages
|   |-- styles.py   dashboard.py   subjects_page.py   topics_page.py
|   |-- planner_page.py   schedule_page.py   progress_page.py
|   |-- algorithm_page.py   settings_page.py
|
|-- tests/                   221 automated tests
|-- docs/                    architecture, algorithm complexity, viva questions
|-- assets/                  (empty; reserved for icons)
```

### Architecture in one paragraph

Four layers, each talking only to the one below it: **ui/** (what you see) calls **modules/** (the rules:
validation, plan generation, overlap checks, progress numbers), which call **database.py** (the only file
with SQL) and **algorithms/** (pure functions with no knowledge of the database or the window).
Every problem is reported as a `DatabaseError` with a friendly message, which the pages show in an error box.
See `docs/ARCHITECTURE.md` for the details.

### Database

SQLite file `study_planner.db` with three tables (foreign keys switched on, all queries parameterized):

* `subjects` (subject_id, subject_name, course_code, description) with unique name and unique code
* `topics` (topic_id, subject_id, topic_name, estimated_duration, priority, deadline, status, created_at),
  priority High/Medium/Low, duration above zero, a topic name is unique inside its subject
* `study_sessions` (session_id, topic_id, session_date, start_time, end_time, allocated_duration, status)

Deleting a subject deletes its topics and their sessions (`ON DELETE CASCADE`).

---

## Troubleshooting

| Problem | Fix |
|---|---|
| `python` is not recognized | Reinstall Python and tick "Add python.exe to PATH", then reopen the terminal. |
| `No module named 'tkinter'` | Windows: run the Python installer again, choose *Modify* and tick "tcl/tk and IDLE". Ubuntu/Debian: `sudo apt install python3-tk`. |
| `No module named 'algorithms'` (or `modules`, `ui`) | You are in the wrong folder. `cd` to the folder that contains `main.py`. |
| PowerShell says running scripts is disabled when activating the venv | Run once: `Set-ExecutionPolicy -Scope CurrentUser -ExecutionPolicy RemoteSigned` |
| A page shows "could not be opened" | Read the error in the terminal; it names the file and line. |
| You want to start from nothing | Settings > **Delete ALL study data**, or close the program and delete `study_planner.db`. |
| You want your data safe | Settings > **Back up database...** |

---

## Limits

* One user, one computer (the data file is local).
* Durations are whole minutes (1 to 1440 per topic); a plan covers up to one day (1440 minutes).
* Dates are typed as `YYYY-MM-DD` and times as `HH:MM` (24-hour).

---

## Documentation

* `docs/ARCHITECTURE.md` - how the project is organised and how the pieces work together
* `docs/ALGORITHM_COMPLEXITY.md` - the nine algorithms with recurrences, complexity and where they are used
* `docs/VIVA_QUESTIONS.md` - likely viva questions with answers