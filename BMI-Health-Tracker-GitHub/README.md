# BMI HEALTH TRACKER
> **Oasis Infobyte Python Programming Internship – Task 2 (Advanced Tier)**  
> *Track your health. Understand your progress.*

---

## 📖 Table of Contents
1. [Project Overview](#-project-overview)
2. [Key Features & Upgrades](#-key-features--upgrades)
3. [Confirmed Defect Resolutions (D1–D9)](#-confirmed-defect-resolutions-d1d9)
4. [Technology Stack](#-technology-stack)
5. [Modular Architecture](#-modular-architecture)
6. [Installation & Setup](#-installation--setup)
7. [How to Run the Application](#-how-to-run-the-application)
8. [Demo Data Generator](#-demo-data-generator)
9. [User Guide & Workflows](#-user-guide--workflows)
10. [Multi-Unit System & BMI Equations](#-multi-unit-system--bmi-equations)
11. [Database Schema & Canonical Storage](#-database-schema--canonical-storage)
12. [Privacy & Anonymization Policy](#-privacy--anonymization-policy)
13. [Automated Testing Suite (67 Tests)](#-automated-testing-suite-67-tests)
14. [Medical & Health Disclaimer](#-medical--health-disclaimer)
15. [Internship & Developer Credits](#-internship--developer-credits)

---

## 🌟 Project Overview

**BMI Health Tracker** is a production-quality desktop wellness application developed for the **Oasis Infobyte Python Programming Internship (Advanced Tier)**. It empowers users to calculate Body Mass Index (BMI), classify physical health categories according to World Health Organization (WHO) standards, maintain longitudinal health records for multiple user profiles, and visualize health trends over time.

Built with a modular, decoupled architecture, this release features multi-unit height and weight inputs ($kg$, $lb$, $cm$, $in$, $ft+in$), real-time conversion previews, a two-step calculation and persistence flow with duplicate protection, WCAG AA compliant contrast aesthetics, and embedded Matplotlib visual analytics without external popup windows.

---

## ✨ Key Features & Upgrades

- **Multi-Unit Measurement System**:
  - **Height**: Centimeters ($cm$), Inches ($in$), and Feet + Inches ($ft + in$) with dynamic field toggling and live conversion preview.
  - **Weight**: Kilograms ($kg$) and Pounds ($lb$) with dynamic standard range guides.
  - Stores height consistently in **canonical centimeters ($cm$)** and weight in **kilograms ($kg$)** in SQLite for 100% database compatibility.
- **Two-Step Calculation & Persistence Flow (Fixes D2)**:
  - `Calculate BMI` previews results, WHO classification, healthy weight range, and guidance without writing to SQLite.
  - Dedicated `Save to History` button commits the record, with a 10-minute duplicate detection guard.
  - Non-blocking auto-dismissing `Toast` notification upon saving.
- **Executive Health Dashboard**:
  - 4 KPI cards: Latest BMI, WHO Category, Latest Weight with single clean delta arrow ($+0.5\text{ kg}$, $-1.2\text{ kg}$, or baseline), and Total Entries.
  - Canvas-drawn **WHO BMI Classification Scale Bar** with active position pointer marker.
  - Canvas-drawn **Recent Trend Sparkline** showing progression across the last 10 measurements.
  - Personalized Healthy Weight Range guidelines based on user's height.
  - Recent Five Measurements table with quick row navigation to History.
- **History Records with Bulk Selection & Instant Filtering**:
  - **Select All Header Checkbox**: Click the table header `☐` / `☑` or the toolbar toggle to select/deselect all currently filtered records.
  - **Individual Record Checkboxes**: Every record includes an interactive checkbox column (`☐` / `☑`) for independent selection.
  - **Dynamic Selection Status**: Real-time counter badge displaying `"X selected"` and one-click `(Deselect All)` action.
  - **Delete Selected**: Danger button enabled strictly when records are selected (`state="normal"` vs `state="disabled"`), displaying selected record count and showing a safe confirmation dialog before executing.
  - **Delete All Records**: Safe profile-specific wipe button (`⚠️ Delete All`) protected by explicit confirmation showing exact record count, strictly scoped to the active user.
  - **Real-Time Text Search & Filtering**: Instant search across dates, weights, heights, BMI scores, and categories; category dropdown; date span pills ($7\text{d}$, $30\text{d}$, $90\text{d}$, All); dynamic height unit display ($cm$, $in$, $ft+in$).
  - **Zebra Striping & Sortable Headers**: Alternating row backgrounds and sortable column headers (ascending/descending).
  - **Dual Professional Empty States**: Informative empty cards when no records exist for the profile vs. when no records match filter criteria.
  - **CSV Export**: One-click export of currently filtered records.
- **Trend Analytics & Visualizations**:
  - Embedded Matplotlib visualization using `FigureCanvasTkAgg` in native dark theme.
  - Single-record fix: tightly frames $\pm 1$ day without artificial multi-year distortion.
  - Multiple-record scaling: dynamic timestamp-based axis formatting.
  - Toggle between **BMI Trend** (with WHO reference lines at 18.5, 25.0, 30.0) and **Weight Trend ($kg$)**.
  - One-click **Export Chart as PNG** via standard save file dialog.
- **Profile Management**:
  - Multi-user isolation with initials avatar badge.
  - Profile switcher combobox, `+ New Profile` modal, and `Manage Profiles` dialog (rename, record count, safe deletion).

---

## 🛠 Confirmed Defect Resolutions (D1–D9)

| Defect ID | Severity | Root Cause | Implemented Resolution | Verified By |
| :--- | :--- | :--- | :--- | :--- |
| **D1** | High | Relative path `DB_NAME = "bmi_records.db"` created empty DBs when launched from other directories. | Anchored database and log paths to `Path(__file__).resolve().parent`. Added optional `BMI_DB_PATH` environment variable override. | `test_db_path_anchoring_and_env_override` |
| **D2** | High | `Calculate BMI` immediately saved to DB, causing accidental duplicate records on repeated clicks. | Two-step workflow: `Calculate` displays preview only; separate `Save to History` saves to DB with a 10-minute duplicate check (`is_recent_duplicate`). | `test_calculator_two_step_flow_fixes_d2`, `test_is_recent_duplicate` |
| **D3** | Medium | Unbounded `app.log` growth and potential logging of private health metrics. | Implemented `RotatingFileHandler` (1 MB max, 2 backups). Enforced strict anonymized logging with zero health metrics or usernames. | Unit and log inspection |
| **D4** | Medium | Header fixed `height=64` with `pack_propagate(False)` clipped subtitles at 100%–150% DPI. | Expanded header to minimum 78px with unconstrained vertical expansion and robust layout hierarchy. | UI smoke tests & visual check |
| **D5** | Medium | Tkinter combobox dropdown listbox rendered white background with unreadable text. | Applied custom `Custom.TCombobox` style with dark fieldbackground, arrow color, and `option_add` listbox colors. | UI theme verification |
| **D6** | Medium | Global `bind_all("<MouseWheel>")` caused cross-widget scrolling leaks. | Created reusable `ScrollableFrame` that binds mousewheel locally on `<Enter>` and unbinds on `<Leave>`. | Reusable widget tests |
| **D7** | Low | White native Windows title bar clashed with deep dark slate palette. | Integrated Windows Desktop Window Manager (DWM) API via `ctypes.windll.dwmapi.DwmSetWindowAttribute` (attribute 20/19). | `theme.apply_dark_title_bar` |
| **D8** | Medium | Muted subtext (#64748B) fell below WCAG AA contrast ratio ($4.5:1$). | Upgraded secondary text to `#94A3B8` ($5.71:1$) and primary teal to `#0F766E` ($5.23:1$). Enforced minimum 9 pt font scale. | `test_theme_contrast.py` (all tests pass) |
| **D9** | Medium | Validation errors triggered modal popups interrupting user typing flow. | Replaced error popups with inline red borders around inputs and localized error message labels under fields. | `test_calculator_two_step_flow_fixes_d2` |

---

## 🛠 Technology Stack

| Technology | Purpose | Specification |
| :--- | :--- | :--- |
| **Python** | Core Language & Runtime | Version 3.12+ |
| **Tkinter & ttk** | Desktop GUI Architecture | Native Python Standard Library (clam theme) |
| **SQLite3** | Relational Database Engine | ACID-compliant, Zero-configuration, Canonical Storage |
| **Matplotlib** | Data Visualization | Version 3.8+ (`FigureCanvasTkAgg` embedded) |
| **unittest** | Automated Verification Suite | Standard Library Test Framework |

> *Note: Pillow has been removed from requirements as the application uses pure native Tkinter drawing and Matplotlib canvas embedding.*

---

## 📂 Modular Architecture

```text
Python-Task2-BMICalculator/
│
├── main.py                   # Application entry point, Tkinter shell, navigation, header & sidebar
├── database.py               # SQLite connection, schema, rotating logs, duplicate guard, CRUD
├── bmi_calculator.py         # Pure math, unit conversions (kg, lb, cm, in, ft+in), validation & WHO rules
├── history_filters.py        # Decoupled filtering, instant search, date ranges, and sorting logic
├── graph.py                  # Matplotlib embedded trend chart widget with date axis scaling
├── demo_data.py              # Safe demonstration data generator for sample profiles
├── requirements.txt          # Production dependencies (matplotlib only)
├── README.md                 # Complete documentation, manual, and architectural guide
├── app.log                   # Local rotating application operational log
│
├── ui/                       # Modern UI modular package
│   ├── __init__.py           # UI package initialization
│   ├── theme.py              # Design tokens (colors, typography, spacing, WCAG AA contrast, DWM title bar)
│   ├── widgets.py            # Reusable widgets (ScrollableFrame, SegmentedControl, Toast, BmiScaleBar, BmiSparkline, Card)
│   └── views/                # Decoupled view modules
│       ├── __init__.py       # Views package export
│       ├── dashboard.py      # DashboardView (KPIs, WHO scale bar, sparkline, healthy range, recent 5)
│       ├── calculator.py     # CalculatorView (multi-unit inputs, two-step save, inline validation)
│       ├── history.py        # HistoryView (search, category filter, date spans, multi-delete, CSV export)
│       ├── analytics.py      # AnalyticsView (range filter, metric toggle, stats row, PNG export)
│       └── about.py          # AboutView (project overview, real tech stack, WHO table, medical disclaimer)
│
├── tests/                    # Comprehensive automated testing suite (59 unit tests)
│   ├── __init__.py
│   ├── test_bmi_calculator.py    # 28 tests: calculations, multi-unit conversions, boundary limits
│   ├── test_database.py          # 15 tests: schema, isolation, path independence (D1), duplicate check (D2), CRUD
│   ├── test_graph.py             # 4 tests: single-record fix, timeline scaling, reference lines, empty states
│   ├── test_history_filters.py   # 6 tests: search, category chips, 7/30/90 cutoffs, sorting, summaries
│   ├── test_theme_contrast.py    # 3 tests: WCAG AA automated color contrast mathematical verification
│   └── test_ui_smoke.py          # 5 tests: headless app initialization, two-step flow, view navigation, search
│
└── .venv/                    # Isolated Python virtual environment
```

---

## 🚀 Installation & Setup

### Prerequisites
- Windows 10/11 operating system.
- Python 3.12 or newer installed.

### Virtual Environment Setup
Open **Windows PowerShell** in the project directory:

```powershell
# Create virtual environment (if not already existing)
python -m venv .venv

# Activate virtual environment
.\.venv\Scripts\Activate.ps1

# Upgrade pip and install dependencies
.\.venv\Scripts\python.exe -m pip install --upgrade pip
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

---

## 🖥 How to Run the Application

Launch the desktop application via PowerShell:

```powershell
.\.venv\Scripts\python.exe main.py
```

---

## 🧪 Demo Data Generator

To test the application with realistic historical data without manual entry, run the demo generator:

```powershell
# Generate sample records for "Demo User"
.\.venv\Scripts\python.exe demo_data.py --user "Demo User" --count 8

# Generate sample records for a custom profile
.\.venv\Scripts\python.exe demo_data.py --user "Alex" --count 10
```

> The generator never overwrites or resets existing database records.

---

## 📘 User Guide & Workflows

### 1. Active Profile Management
- The top header displays your active username and an initials avatar badge.
- Click **+ New Profile** to register a new user.
- Click **⚙ Manage** to rename profiles, inspect total records, or safely delete unused profiles.

### 2. BMI Calculator & Two-Step Save Flow
1. Select weight unit: `Kilograms (kg)` or `Pounds (lb)`.
2. Select height unit: `Centimeters (cm)`, `Inches (in)`, or `Feet + Inches (ft + in)`.
3. Fill in measurements. Observe the **Live Conversion Preview** updating in real time.
4. Click **⚖ Calculate BMI**:
   - Inputs are validated inline (red borders and error text appear if values are invalid; no disruptive popups).
   - Results appear in the preview card on the right (BMI score, WHO badge, healthy weight range, guidance).
   - Notice: this does **not** save to the database yet.
5. Click **💾 Save to History**:
   - The record is safely stored in SQLite.
   - If an identical measurement was saved within the past 10 minutes, a confirmation dialog appears to prevent accidental duplicates.
   - A green toast confirms: *"✓ Record successfully saved to history!"*
   - The button transitions to disabled *"✓ Saved to History"*.

### 3. History Records Management
- **Search**: Type in the search box to filter records instantly across dates, values, and categories.
- **Category Filter**: Filter by *Underweight*, *Normal*, *Overweight*, or *Obese*.
- **Date Span**: Select *All*, *7 Days*, *30 Days*, or *90 Days*.
- **Height Unit Toggle**: View historical heights in $cm$, $in$, or $ft + in$ on the fly.
- **Sorting**: Click any column heading to toggle ascending / descending order.
- **Delete Selected**: Multi-select rows using `Ctrl` or `Shift` and click **🗑 Delete Selected**.
- **Export CSV**: Click **📥 Export CSV** to export filtered records.

### 4. Trend Analytics & Chart Export
- View your longitudinal trend line with shaded WHO category zones.
- Switch timeframe: *Last 30 Days*, *Last 90 Days*, or *All Time*.
- Toggle metric: **BMI Trend** vs **Weight Trend (kg)**.
- Click **📥 Export Chart (PNG)** to save the high-resolution figure.

---

## 📐 Multi-Unit System & BMI Equations

### BMI Formula

$$\text{BMI} = \frac{\text{Weight (kg)}}{\left[\text{Height (m)}\right]^2}$$

### Unit Conversion Equations
- **Centimeters to Meters**:
  $$\text{Height (m)} = \frac{\text{Height (cm)}}{100}$$
- **Inches to Meters**:
  $$\text{Height (m)} = \frac{\text{Height (in)} \times 2.54}{100}$$
- **Feet & Inches to Meters**:
  $$\text{Height (m)} = \frac{\left[(\text{Feet} \times 12) + \text{Inches}\right] \times 2.54}{100}$$
- **Pounds to Kilograms**:
  $$\text{Weight (kg)} = \frac{\text{Weight (lb)}}{2.20462}$$

#### Equivalency Verification ($65.0\text{ kg}$ weight):
| Input Measurement | Converted Height | Calculated BMI | WHO Category |
| :--- | :--- | :--- | :--- |
| **$168.0\text{ cm}$** | $1.6800\text{ m}$ | **$23.03$** | Normal Weight |
| **$66.14\text{ in}$** | $1.6800\text{ m}$ | **$23.03$** | Normal Weight |
| **$5\text{ ft } 6.0\text{ in}$** | $1.6764\text{ m}$ | **$23.13$** | Normal Weight |

---

## 🗄 Database Schema & Canonical Storage

The application uses an ACID-compliant **SQLite3** database (`bmi_records.db`). Height is always stored in **canonical centimeters ($cm$)** and weight in **kilograms ($kg$)** to maintain compatibility across all measurement modes.

### Table: `users`
| Column | Type | Constraints | Description |
| :--- | :--- | :--- | :--- |
| `id` | `INTEGER` | `PRIMARY KEY AUTOINCREMENT` | Unique user profile ID |
| `username` | `TEXT` | `UNIQUE NOT NULL COLLATE NOCASE` | Profile username |
| `created_at` | `TEXT` | `NOT NULL` | Registration timestamp |

### Table: `bmi_records`
| Column | Type | Constraints | Description |
| :--- | :--- | :--- | :--- |
| `id` | `INTEGER` | `PRIMARY KEY AUTOINCREMENT` | Unique calculation record ID |
| `user_id` | `INTEGER` | `FOREIGN KEY (user_id) REFERENCES users(id)` | Foreign key link to profile |
| `username` | `TEXT` | `NOT NULL` | User identifier |
| `weight` | `REAL` | `NOT NULL` | Recorded weight in kilograms |
| `height` | `REAL` | `NOT NULL` | Canonical height in centimeters |
| `bmi` | `REAL` | `NOT NULL` | Computed BMI score |
| `category` | `TEXT` | `NOT NULL` | WHO category classification |
| `created_at` | `TEXT` | `NOT NULL` | Measurement timestamp |

---

## 🔒 Privacy & Anonymization Policy

In accordance with strict healthcare application privacy standards:
1. **Zero Health Metrics in Logs**: Weight, height, BMI values, and health categories are **never** written to `app.log` or standard output.
2. **Zero Profile Names in Logs**: Usernames and profile identifiers are omitted from log files.
3. **Rotating Log Management**: `app.log` rotates automatically at 1 MB with a maximum of 2 backups to prevent disk saturation.

---

## 🧪 Automated Testing Suite (67 Tests)

The automated test suite contains **67 unit tests** across six test modules, all passing:

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -t . -v
```

### Test Suite Breakdown:

| Test Module | Test Count | Scope of Verification |
| :--- | :---: | :--- |
| `tests/test_bmi_calculator.py` | 28 | Pure BMI math, WHO classifications, $cm$/$in$/$ft+in$ height conversions, $kg$/$lb$ weight conversions, realistic boundary validations, and disclaimer string content. |
| `tests/test_database.py` | 17 | Schema creation, multi-user isolation, single deletion, bulk deletion with user isolation, delete all user records, canonical storage, statistics aggregation, path independence (D1), and duplicate detection (D2). |
| `tests/test_graph.py` | 4 | Date axis scaling fix (single record $\pm 1$ day vs multiple records), WHO reference lines at 18.5, 25.0, 30.0, and empty-state rendering. |
| `tests/test_history_filters.py` | 6 | Text search across dates and fields, category chip filters, 7/30/90 day cutoff logic, ascending/descending sorting, and summary strings. |
| `tests/test_theme_contrast.py` | 3 | Automated mathematical verification of WCAG AA compliance ($\ge 4.5:1$ contrast ratio) across all text, background, and button combinations. |
| `tests/test_ui_smoke.py` | 11 | Headless Tkinter app initialization, view navigation across all 5 pages, profile switching, two-step calculate-then-save workflow, history table search, bulk selection with Select All, independent toggles, profile-isolated deletion, single-record dashboard guidance, trend analytics $< 2$ records explanation, and developer credit consistency. |
| **Total** | **67** | **100% Passed** |

---

## ⚕ Medical & Health Disclaimer

> **IMPORTANT**:  
> **BMI is a general screening measure and is not a medical diagnosis. It may not be appropriate for every individual. Consult a qualified healthcare professional for personalized advice.**

This software is designed solely for informational, wellness tracking, and educational purposes and does not provide clinical diagnoses.

---

## 🎓 Internship & Developer Credits

- **Internship Program**: Oasis Infobyte Python Programming Internship (OIBSIP)
- **Domain**: Python Programming
- **Task Assigned**: Task 2 – BMI Calculator (Advanced Tier)
- **Developer Credit**: Sujit Prajapati / Oasis Infobyte Intern
- **Application Version**: 1.1.0 (Advanced Tier Multi-Unit Polish)
- **Status**: Production Quality / Complete
