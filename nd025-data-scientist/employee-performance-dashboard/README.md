# Employee Performance Dashboard

Udacity Data Scientist Nanodegree (nd025), Project: Data Science Dashboard (Software Engineering for Data Scientists).

A FastHTML dashboard for managers. It shows the performance events of one employee or a whole team, the manager notes, and the predicted risk that the employee (or the team on average) is recruited by another company. The data comes from the `employee_events` Python package, which wraps the SQL queries against `employee_events.db`.

![Team view of the dashboard](docs/dashboard_team.jpg)

## What is implemented

- **Python package `employee_events`** (`python-package/`):
  - `QueryMixin` (in `sql_execution.py`) opens a connection to the SQLite database, runs a query, closes the connection and returns a DataFrame (`pandas_query`) or a list of tuples (`query`).
  - `QueryBase(QueryMixin)` holds the queries shared by employees and teams (`event_counts`, `notes`).
  - `Employee` and `Team` subclass it with `names`, `username` (using the `@query` decorator) and `model_data`.
  - The package is built as `python-package/dist/employee_events-0.0.tar.gz` and installed from that file via `requirements.txt`.
- **Dashboard** (`report/dashboard.py`), built by subclassing the components in `report/base_components` and `report/combined_components`:
  - `Header` shows "Employee Performance" or "Team Performance", depending on the selection.
  - `ReportDropdown` and `DashboardFilters` select the employee or team.
  - `LineChart` plots cumulative positive and negative events.
  - `BarChart` shows the predicted recruitment risk from `assets/model.pkl` (the team mean for teams), coloured on a green-to-red scale.
  - `NotesTable` lists the manager notes.
  - Routes: `/`, `/employee/{id}` and `/team/{id}`. Non-numeric ids return 404 before reaching SQL.
- **Tests** (`tests/`): the 5 required pytest functions in `test_employee_events.py` (`db_path` fixture, database and table checks) plus `test_queries.py`, which tests the installed package's queries (15 tests in total).
- **GitHub Actions**: `.github/workflows/test.yml` builds the package, installs `requirements.txt` and runs pytest on every push and pull request to `main` (Python 3.10 and 3.12). `lint.yml` runs flake8.

## Setup and run

Python 3.10 or newer.

```bash
python -m venv .venv && source .venv/bin/activate
pip install --upgrade pip setuptools
(cd python-package && python setup.py sdist)    # builds dist/employee_events-0.0.tar.gz
pip install -r requirements.txt                 # installs the package and all dependencies
pytest                                          # 15 tests
cd report && python dashboard.py                # http://localhost:5001
```

`requirements.txt` pins `fastlite<0.1`, `starlette<0.42` and `fastcore<1.8`. The pinned `python-fasthtml==0.8.0` does not work with the newer releases of these libraries, which a fresh install would otherwise pick.

After changing code in `python-package/`, rebuild the sdist and reinstall (`pip install --force-reinstall python-package/dist/employee_events-0.0.tar.gz`).

---

## Original README (Udacity starter)


### Software Engineering for Data Scientists 

This repository contains starter code for the **Software Engineering for Data Scientists** final project. Please reference your course materials for documentation on this repository's structure and important files. Happy coding!

### Repository Structure
```
├── README.md
├── assets
│   ├── model.pkl
│   └── report.css
├── env
├── python-package
│   ├── employee_events
│   │   ├── __init__.py
│   │   ├── employee.py
│   │   ├── employee_events.db
│   │   ├── query_base.py
│   │   ├── sql_execution.py
│   │   └── team.py
│   ├── requirements.txt
│   ├── setup.py
├── report
│   ├── base_components
│   │   ├── __init__.py
│   │   ├── base_component.py
│   │   ├── data_table.py
│   │   ├── dropdown.py
│   │   ├── matplotlib_viz.py
│   │   └── radio.py
│   ├── combined_components
│   │   ├── __init__.py
│   │   ├── combined_component.py
│   │   └── form_group.py
│   ├── dashboard.py
│   └── utils.py
├── requirements.txt
├── start
├── tests
    └── test_employee_events.py
```

### employee_events.db

```mermaid
erDiagram

  employee {
    INTEGER employee_id PK
    TEXT first_name
    TEXT last_name
    INTEGER team_id
    
  }

  employee_events {
    TEXT event_date
    INTEGER employee_id FK
    INTEGER team_id FK
    INTEGER positive_events
    INTEGER negative_events
  }

  notes {
    INTEGER employee_id PK
    INTEGER team_id PK
    TEXT note
    TEXT note_date PK
  }

  team {
    INTEGER team_id PK
    TEXT team_name
    TEXT shift
    TEXT manager_name
  }

  team ||--o{ employee_events : "team_id"
  employee ||--o{ employee_events : "employee_id"
  notes }o--o{ employee_events : ""
```
