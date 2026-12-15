# lagradacherrylen5
# Balbagon Resident Information System

A desktop resident management application built with Python, CustomTkinter,
SQLite, and tkcalendar.

## Requirements

- Windows
- Python 3.10 or newer
- Tkinter (included with standard Python installations on Windows)

## Setup

```powershell
py -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

## Initialize the administrator

```powershell
python setup_admin.py
```

Create the database and an approved administrator account when starting the
system for the first time.

## Run

```powershell
python main.py
```

The application creates `balbagon_resident.db` automatically in the project
directory. This database is local application data and is intentionally
excluded from Git by `.gitignore`.