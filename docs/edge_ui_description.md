# Edge Desktop Application — User Interface Description

## Overview

The edge application is a PyQt6 desktop application that implements a
**master-detail navigation pattern**. It is divided into two distinct
full-screen pages managed by a `QStackedWidget`:

---

## Page 0 — Overview (Camera Grid)

The default screen presents a **two-by-two grid of clickable room cards**.
Each card contains:

- A **live camera thumbnail** fed from the room's configured RTSP stream.
- A **status pill** in the top-right corner indicating the camera state:
  - `● Live` (green) — stream is connected and frames are being received.
  - `○ Reconnecting…` (yellow) — stream was lost and is being retried.
  - `● Offline` (red) — camera is unreachable.
- The **room location** label in the footer.
- A **today's attendance count** (e.g., `5 today`) updated in real time as
  students are confirmed in that room during the current session.

Clicking any room card navigates (drills down) to the detail view for that
room.

---

## Page 1 — Detail View (Single Room)

Opened by clicking a room card on the overview. The layout is a horizontal
split:

### Left — Live Camera Feed (65% width)

- A **large live video feed** from the selected room's camera.
- A **header strip** containing:
  - A `← Back` button that returns to the overview grid.
  - The room name.
  - A **Live / Reconnecting status pill**.
- A **flash bar** at the bottom of the feed that briefly highlights the name
  and status of each newly confirmed student (green for Present, yellow for
  Late), then returns to a neutral "Waiting for detections…" state after
  4 seconds.

### Right — Sidebar (35% width)

Three stacked cards:

1. **Active Schedule card** — shows the current subject name, year and section
   (e.g., `Year 4A`), and the class time range (e.g., `16:00 – 17:00`).
   Populated automatically from the schedule mapper when the room is opened.

2. **Today's Stats card** — three large numeric counters:
   - `Total` — total students confirmed in this session.
   - `Present` (green) — confirmed on time.
   - `Late` (yellow) — confirmed after the grace period.

3. **Recognition Log** — a scrollable list of attendance events for this
   session. Each entry shows:
   - A colour-coded avatar (initials if no photo registered).
   - The student's full name.
   - Camera name, confidence score, and timestamp.
   - A status badge: `Present`, `Late`, `Absent`, or `Permission`.

   Events that fired while the operator was on the overview are **replayed
   into the log** automatically when the room is opened, so no records are
   missed.

---

## Live Feed Overlays

Recognition results are drawn directly onto each camera frame using OpenCV
before the frame is displayed. The overlay colours are:

| Colour | Meaning |
|--------|---------|
| **Green** box + name label | Face matched to an enrolled student (verifying or confirmed) |
| **Cyan** box + `Unknown` | Face detected but no match found within the similarity threshold |
| **Red** box + `CHEAT` + blurred region | Spoofing attempt detected (printed photograph or screen display) |
| **Grey** box + `No Class` | Face detected but no active schedule is mapped to this camera at the current time |
| **Grey** box + name + `✓` | Student already confirmed in this session (cooldown active) |

During the **verification phase** (before the required consecutive-frame
count is reached), the student's name and current confidence score are shown
below the bounding box alongside a `Verifying N/8` counter. Once the count
is met, attendance is posted to the cloud and the overlay switches to the
confirmed green checkmark style.

---

## Header Bar

Displayed persistently at the top of the window across both pages. Contains:

| Element | Description |
|---------|-------------|
| **Branding** | `● FaceTrack EDGE` logo with accent dot |
| **Breadcrumb** | `/  Overview` or `/  Room 001` — updates on navigation |
| **InsightFace chip** | Green `● InsightFace` when model loaded, red `✕` on error |
| **YOLO chip** | Green `● YOLO` when anti-spoof model loaded, red `✕` on error |
| **Redis chip** | Green `● Redis` when vector database connected, red `✕` on error |
| **Theme toggle** | `🌙` / `☀️` button — switches between dark and light theme instantly |
| **Live clock** | Current time updated every second (HH:MM:SS) |

---

## Theme System

The application supports **dark and light themes** switchable at runtime via
the header toggle button. Theming is implemented through a `Theme` singleton
class holding two colour dictionaries (`DARK` and `LIGHT`). Every widget
exposes a `refresh_theme()` method that re-applies `setStyleSheet()` calls
using resolved colour tokens, enabling full-application theme switching
without restarting.

---

## Thesis Paragraph (corrected version of [29])

> The edge server user interface is a PyQt6 desktop application that implements a master-detail navigation pattern. The overview screen presents a two-by-two grid of clickable room cards, each showing a live camera thumbnail, a connection status indicator, and a running count of attendance events recorded in the current session. Clicking a room card opens the detail view, which divides the screen into a large live camera feed on the left and a sidebar on the right containing the active class schedule, session statistics (Total, Present, and Late), and a scrollable recognition log. The live feed overlays recognition results directly on each frame using OpenCV: a green bounding box with the student's name for faces being verified or confirmed, a cyan box labelled "Unknown" for unrecognized faces, a blurred region with a red box and "CHEAT" label for detected spoofing attempts such as printed photographs or screen displays, and a grey box labelled "No Class" when no active schedule is mapped to that camera at the current time. The persistent header bar displays the application branding, a breadcrumb indicating the current page, status chips showing whether InsightFace, YOLO, and Redis are operational, a dark and light theme toggle, and a live clock updated every second. [29]
Master view — the 2×2 camera

Nginx on the GCP VM is using a self-signed certificate instead of a trusted one.