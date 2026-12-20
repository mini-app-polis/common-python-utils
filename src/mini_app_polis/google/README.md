# Google API Utilities (Unified Interface)

This module provides a **single, stable, high-level interface** for interacting with Google APIs (currently **Sheets** and **Drive**) across all Kaiano projects.

It is designed to:
- Eliminate duplicated Google API boilerplate
- Centralize authentication and retry logic
- Provide a small, predictable API surface
- Remain stable as internal implementations evolve

External projects should **never** import `googleapiclient` directly.  
They should only interact with Google via `GoogleAPI`.

---

## ✨ Key Design Goals

- **One front door**: `GoogleAPI`
- **Centralized retry/backoff** for all Google API calls
- **Small, intentional surface area**
- **Plain Python inputs & outputs**
- **Safe for reuse across many repos**

---

## 📦 Package Structure

```text
google/
├── __init__.py          # exports GoogleAPI
├── google.py            # GoogleAPI (public entry point)
├── _auth.py             # credentials + service builders (private)
├── _retry.py            # retry/backoff logic (private)
├── sheets.py            # SheetsFacade
├── sheets_formatting.py # SheetsFormatter (SheetsFacade.formatter)
├── drive.py             # DriveFacade
├── calendar.py          # CalendarFacade (read-only events)
├── places.py            # PlacesFacade (a named place's city and country)
├── types.py             # small dataclasses (e.g. DriveFile)
└── errors.py            # custom exceptions
```

### Public vs Private
- **Public API:** `GoogleAPI`, `SheetsFacade`, `DriveFacade`, `CalendarFacade`, `PlacesFacade`
- **Private internals:** `_auth.py`, `_retry.py`

Callers should treat anything prefixed with `_` as internal and unstable.

---

## 🚪 The Single Entry Point: `GoogleAPI`

### Import
```python
from mini_app_polis.google import GoogleAPI
```

### Construction

```python
g = GoogleAPI.from_env()
```

Supported construction methods:

| Method | Description |
|------|------------|
| `GoogleAPI.from_env()` | Load credentials from environment (recommended) |
| `GoogleAPI.from_service_account_file(path)` | Load from a service account JSON file |

---

## 🧠 Architecture Overview

```text
External Repo
    |
    v
GoogleAPI
 ├── sheets  -> SheetsFacade
 └── drive   -> DriveFacade
        |
        v
 Central retry + auth + logging
```

---

## 📊 SheetsFacade Interface

Accessed via:

```python
g.sheets
```

### Read Operations

```python
read_values(spreadsheet_id, a1_range) -> list[list[str]]
get_metadata(spreadsheet_id) -> dict
get_sheet_id(spreadsheet_id, sheet_name) -> int
```

### Write Operations

```python
write_values(spreadsheet_id, a1_range, values, value_input_option="RAW")
append_values(spreadsheet_id, a1_range, values, value_input_option="RAW")
clear(spreadsheet_id, a1_range)
```

### Structure / Formatting

```python
ensure_sheet_exists(spreadsheet_id, sheet_name, headers=None)
batch_update(spreadsheet_id, requests)
sort_sheet(
    spreadsheet_id, sheet_name, column_index, ascending=True, start_row=2, end_row=None
)
```

---

## 📁 DriveFacade Interface

Accessed via:

```python
g.drive
```

or, when the service account's details arrive as separate values rather than
`GOOGLE_CREDENTIALS_JSON`, and only a narrow scope is wanted:

```python
from mini_app_polis.google.drive import DriveFacade

drive = DriveFacade.from_service_account_info(
    {
        "client_email": ...,
        "private_key": ...,
        "token_uri": "https://oauth2.googleapis.com/token",
    },
    scopes=["https://www.googleapis.com/auth/drive.file"],
)
```

### File Discovery

```python
list_files(parent_id, mime_type=None, name_contains=None, trashed=False) -> list[DriveFile]
find_file_in_folder(parent_folder_id, name=..., mime_type=None) -> file_id | None
find_files_by_app_property(parent_folder_id, key=..., value=...) -> list[file_id]
get_file_name(file_id) -> str
```

`find_files_by_app_property` matches Drive `appProperties` (set via the
`app_properties=` keyword below), which is private to this app and survives
renames, so it is the reliable way to find a file the app created.

### Folder Management

```python
ensure_folder(parent_id, name) -> folder_id
```

`ensure_folder` caches ids per process. After a failure that may mean a cached
folder no longer exists, call the module-level
`mini_app_polis.google.drive.clear_folder_cache()`.

### File Operations

```python
copy_file(file_id, parent_folder_id=None, name=None, app_properties=None) -> new_file_id
move_file(file_id, new_parent_id=..., remove_from_parents=True)
upload_file(filepath, parent_id=..., dest_name=None, mime_type=None) -> file_id
upload_bytes(parent_id=..., filename=..., content=..., mime_type=..., app_properties=None, resumable=False) -> file_id  # resumable=True for files over 5 MB
download_file(file_id, dst_path)
delete_file(file_id)
```

### Sharing

```python
share_with_readers(file_id, emails) -> ShareResult(shared, failed)
```

Grants `reader` to each address without Drive's notification email. Addresses
are trimmed, lowercased, validated and de-duplicated first; per-address
failures are returned in `failed`, never raised.

---

## 🔁 Retry & Backoff Policy

All Google API calls are wrapped in a **single shared retry system**.

### Automatically retried errors
- HTTP **5xx**
- HTTP **429** (Too Many Requests)
- HTTP **408**
- HTTP **403** *only if quota / rate-limit related*

Retry behavior:
- Exponential backoff
- Jitter applied to avoid thundering herds
- Detailed logging on retries
- Inside `mini_app_polis.deadline.run_deadline`, no attempt starts past the
  deadline (`RunDeadlineReached`) and no backoff that would cross it is
  taken (the last error is re-raised); `without_run_deadline()` lifts the
  deadline for cleanup that must still run

---

## 🔐 Authentication

Authentication is handled centrally in `_auth.py`.

Supported sources:
- Environment variables
- Service account JSON file
- In-memory service account info (dict)

External repos **never** build clients directly.

---

## 🧪 Testing Strategy

- `GoogleAPI` supports injected services for unit tests
- Retry logic can be mocked or bypassed
- No global state required

---

## 🧭 Migration Guide

### Old
```python
from mini_app_polis.google.sheets import get_sheets_service, read_sheet

svc = get_sheets_service()
rows = read_sheet(svc, sid, "Sheet1!A2:C")
```

### New
```python
from mini_app_polis.google import GoogleAPI

g = GoogleAPI.from_env()
rows = g.sheets.read_values(sid, "Sheet1!A2:C")
```

---

## 📦 Stability Contract

- `GoogleAPI`, `SheetsFacade`, and `DriveFacade` are **stable**
- Internal modules may change without notice
- New functionality should be added via facade methods

---

## ✅ Summary

If you need Google access in a Kaiano project, start here:

```python
from mini_app_polis.google import GoogleAPI
```

Everything else is an implementation detail.

---

## 📅 Calendar (read-only)

`CalendarFacade` is built on its own, not through `GoogleAPI`: it asks for
the read-only calendar scope only, so nothing built on it can change a
calendar. The calendar's id comes from `GOOGLE_CALENDAR_ID` (or
`calendar_id=`), never from code.

```python
from mini_app_polis.google import CalendarFacade

events = CalendarFacade.from_env().list_events(start, end)  # aware datetimes
```

Each `CalendarEvent` has `id`, `summary`, `start`, `end`, `all_day`,
`location` and `description`. Recurring events are expanded into their
occurrences; cancelled occurrences are left out.

---

## 📍 Places

`PlacesFacade` finds a named place's city and country with the Places API
(New) text search, as the service account with the cloud-platform scope.
A calendar event's location is often just the name of a place picked from
Maps; this turns that name into an address. The Places API must be enabled,
with billing, in the service account's project.

```python
from mini_app_polis.google import PlacesFacade

place = PlacesFacade.from_env().address("Hyatt Regency Dulles")
# PlaceAddress(city="Herndon", region="VA", country="US",
#              time_zone="America/New_York"), or None
```

Only `places.addressComponents` and `places.timeZone` are asked for, both in
the Text Search Pro tier. `time_zone` is None when Places gives none. A failed
request raises.
