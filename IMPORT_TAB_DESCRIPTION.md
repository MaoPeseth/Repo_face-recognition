# Import Tab (import_tab.py)

## Purpose

Bulk student import from Excel templates with bilingual support and face capture integration.

## Main Features

| Feature            | Details                                                                           |
| ------------------ | --------------------------------------------------------------------------------- |
| **Excel Template** | 7 columns: student_id, name_en, name_kh, year, section, contact, picture_path     |
| **Import**         | File dialog → header normalization → validation → save to DB                      |
| **Validation**     | Required fields, duplicates, year (1-6), photo paths verified                     |
| **Header Mapping** | Flexible aliases (studentid/ID → student_id, nameen/name_english → name_en, etc.) |
| **Results Table**  | Color-coded output: green=saved, red=error                                        |
| **Async Sync**     | `ImportSyncWorker` (QThread) syncs profiles non-blocking                          |
| **Face Queue**     | Lists students needing capture; double-click or button to start                   |

## UI Sections

- **Title bar**: Download template, import file, sync now
- **Stats cards**: Last import count, students needing faces, last sync time
- **Face table**: Shows pending students (5 columns: ID, name_en, name_kh, year/section, photo)
- **Results table**: Import outcome per row (status + message)

## Key Methods

- `_import_template()`: Main import logic
- `_normalize_headers()`: Flexible column name mapping
- `_parse_year()`: Validate year 1-6
- `_stat_card()`: Create stats display
- `_show_results()`: Display import results

## Dependencies

- PyQt6 (UI, threading, tables)
- openpyxl (Excel creation/loading)
- core.local_db (queries & saves)
- core.uploader (cloud sync)

## Signals

- `import_done`: After import/sync completes
- `capture_requested`: User selects student for face capture

## Workflow

Download template → Fill data → Import → Auto-sync → Face queue → Capture faces
