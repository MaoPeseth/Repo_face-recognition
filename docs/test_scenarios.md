# FaceTrack — Face Recognition Accuracy Evaluation
## Test Scenario Document

> System: InsightFace buffalo_sc · YOLO Anti-Spoofing · REQUIRED_FRAMES=100 will change base on whether ani-spooing which sycognize of the effectioncy · SIMILARITY_THRESHOLD=0.40  
> Location: [RUPP / 001 Stem building ]  
> Date: _____16 jun 2026__________  
> Tester: _______________

CAMERA USED IN THIS TEST
─────────────────────────────────────────────────
Brand / Model     : [your webcam brand]
Resolution        : 1280 × 720 px
Actual FPS        : 29.9 fps
TTFA              : 3.3 seconds  (at REQUIRED_FRAMES=100)
Connection        : USB
---
## Required Resources

### People
| Role | Count | Description |
|---|---|---|
| Tester / Operator | 1 | Runs the system, records results |
| Registered subjects | 5–10 | Students enrolled in the face database |
| Unregistered impostors | 3–5 | Students NOT enrolled — used for FAR tests only |
| **Total** | **9–16** | Minimum 6 people to run all scenarios |

### Equipment
| Item | Quantity | Purpose |
|---|---|---|
| IP Camera (or laptop webcam) | 1 | Live feed for recognition |
| Laptop / PC running Edge app | 1 | Runs InsightFace + YOLO |
| Measuring tape | 1 | Mark floor distances |
| Masking tape | 1 roll | Mark floor positions and angles |
| Printed A4 photo (each subject) | 1 per subject | Anti-spoofing test |
| Smartphone per subject | 1 per subject | Anti-spoofing screen test |
| Desk lamp or standing lamp | 1–2 | Simulate lighting conditions |
| Stopwatch / phone timer | 1 | Measure TTFA |
| Notebook + pen | 1 | On-the-spot result logging |
| This document (printed) | 1 copy | Checklist during testing |

### Floor Setup (mark with tape before testing)

```
                      CAMERA
                        │
          ──────────────┼──────────────
                        │
          ─── 1.0 m ───►│◄─── 1.0 m ───
                        │
          ─── 1.5 m ───►│◄─── 1.5 m ───   ← Recommended test lines
                        │
          ─── 2.0 m ───►│◄─── 2.0 m ───
                        │
          ─── 2.5 m ───►│◄─── 2.5 m ───
                        │
          ─── 3.0 m ───►│◄─── 3.0 m ───


  Angle marks at 1.5 m line:
       45°  30°  15°  0°  15°  30°  45°
        L    L    L   │    R    R    R
```

---

## Pre-Test Setup Checklist

```
□ Edge application is running and all 4 cameras are connected
□ Cloud server is reachable (https://facetrack-teed.duckdns.org)
□ All registered subjects have been enrolled (75-sample registration)
□ Impostors confirmed NOT in the database
□ Floor tape marks placed at 1.0 m, 1.5 m, 2.0 m, 2.5 m, 3.0 m
□ Angle marks placed at 0°, 15°, 30°, 45° (left and right)
□ Camera mounted at 130–140 cm height, slight downward tilt 10–15°
□ Room lighting set to standard indoor fluorescent (baseline)
□ Recognition log panel visible on screen for tester to observe
□ Stopwatch ready
□ Result tables in this document ready to fill
```

---

## Scenario 1 — Camera Distance Test

**Objective:** Find the maximum reliable recognition distance.  
**People needed:** 1 registered subject + 1 tester  
**Time estimate:** 20 minutes

### Procedure
1. Subject stands at the **1.0 m** tape mark, faces camera directly (0°)
2. Tester starts stopwatch when subject enters the 1.0 m line
3. Wait until attendance is marked OR wait 15 seconds (timeout)
4. Record result in table below
5. Repeat 5 attempts at each distance
6. Move to next distance line (1.5 m, 2.0 m, 2.5 m, 3.0 m)

### Result Table — Scenario 1

Subject ID: _______________ | Subject Name: _______________

| Distance | Attempt | Marked? (Y/N) | TTFA (sec) | det_score | Distance (cosine) |
|---|---|---|---|---|---|
| 1.0 m | 1 | | | | |
| 1.0 m | 2 | | | | |
| 1.0 m | 3 | | | | |
| 1.0 m | 4 | | | | |
| 1.0 m | 5 | | | | |
| 1.5 m | 1 | | | | |
| 1.5 m | 2 | | | | |
| 1.5 m | 3 | | | | |
| 1.5 m | 4 | | | | |
| 1.5 m | 5 | | | | |
| 2.0 m | 1 | | | | |
| 2.0 m | 2 | | | | |
| 2.0 m | 3 | | | | |
| 2.0 m | 4 | | | | |
| 2.0 m | 5 | | | | |
| 2.5 m | 1 | | | | |
| 2.5 m | 2 | | | | |
| 2.5 m | 3 | | | | |
| 2.5 m | 4 | | | | |
| 2.5 m | 5 | | | | |
| 3.0 m | 1 | | | | |
| 3.0 m | 2 | | | | |
| 3.0 m | 3 | | | | |
| 3.0 m | 4 | | | | |
| 3.0 m | 5 | | | | |

**TAR per distance** (calculate after all attempts):

| Distance | Marked / 5 | TAR (%) | Avg TTFA (sec) |
|---|---|---|---|
| 1.0 m | /5 | % | sec |
| 1.5 m | /5 | % | sec |
| 2.0 m | /5 | % | sec |
| 2.5 m | /5 | % | sec |
| 3.0 m | /5 | % | sec |

**Conclusion — Optimal distance:** _______________ m  
**Notes:** _______________________________________________

---

## Scenario 2 — Head Pose / Angle Test

**Objective:** Find the acceptable head rotation range for reliable recognition.  
**People needed:** 1 registered subject + 1 tester  
**Time estimate:** 30 minutes  
**Fixed distance:** 1.5 m from camera

### Procedure
1. Subject stands at the **1.5 m** mark
2. For each angle: subject turns head to that direction (use tape marks on floor as guide)
3. Stand still for up to 10 seconds
4. Record whether attendance was marked
5. Do 5 attempts per angle

### Result Table — Scenario 2

Subject ID: _______________ | Subject Name: _______________

| Head Angle | Attempt | Marked? (Y/N) | det_score | Notes |
|---|---|---|---|---|
| 0° (straight) | 1 | | | |
| 0° (straight) | 2 | | | |
| 0° (straight) | 3 | | | |
| 0° (straight) | 4 | | | |
| 0° (straight) | 5 | | | |
| 15° Left | 1 | | | |
| 15° Left | 2 | | | |
| 15° Left | 3 | | | |
| 15° Left | 4 | | | |
| 15° Left | 5 | | | |
| 30° Left | 1 | | | |
| 30° Left | 2 | | | |
| 30° Left | 3 | | | |
| 30° Left | 4 | | | |
| 30° Left | 5 | | | |
| 45° Left | 1 | | | |
| 45° Left | 2 | | | |
| 45° Left | 3 | | | |
| 45° Left | 4 | | | |
| 45° Left | 5 | | | |
| 15° Right | 1 | | | |
| 15° Right | 2 | | | |
| 15° Right | 3 | | | |
| 15° Right | 4 | | | |
| 15° Right | 5 | | | |
| 30° Right | 1 | | | |
| 30° Right | 2 | | | |
| 30° Right | 3 | | | |
| 30° Right | 4 | | | |
| 30° Right | 5 | | | |
| 45° Right | 1 | | | |
| 45° Right | 2 | | | |
| 45° Right | 3 | | | |
| 45° Right | 4 | | | |
| 45° Right | 5 | | | |
| Look up (+20°) | 1 | | | |
| Look up (+20°) | 2 | | | |
| Look up (+20°) | 3 | | | |
| Look up (+20°) | 4 | | | |
| Look up (+20°) | 5 | | | |
| Look down (−20°) | 1 | | | |
| Look down (−20°) | 2 | | | |
| Look down (−20°) | 3 | | | |
| Look down (−20°) | 4 | | | |
| Look down (−20°) | 5 | | | |

**TAR per angle** (summary):

| Angle | Marked / 5 | TAR (%) |
|---|---|---|
| 0° (straight) | /5 | % |
| 15° Left | /5 | % |
| 30° Left | /5 | % |
| 45° Left | /5 | % |
| 15° Right | /5 | % |
| 30° Right | /5 | % |
| 45° Right | /5 | % |
| Look up +20° | /5 | % |
| Look down −20° | /5 | % |

**Conclusion — Maximum acceptable angle:** _______________ °  
**Notes:** _______________________________________________

---

## Scenario 3 — Lighting Condition Test

**Objective:** Measure TAR under different lighting environments.  
**People needed:** 1 registered subject + 1 tester  
**Time estimate:** 25 minutes  
**Fixed distance:** 1.5 m | Fixed angle: 0°

### Lighting Conditions
- **Condition A** — Standard indoor fluorescent ceiling light (baseline)
- **Condition B** — Dim light (turn off 1–2 ceiling lights or use curtains)
- **Condition C** — Bright side light (desk lamp pointing from left or right at subject's face)
- **Condition D** — Backlit (window or lamp directly behind the subject)
- **Condition E** — Mixed (some lights on, some off, partial shadow)

### Result Table — Scenario 3

Subject ID: _______________ | Subject Name: _______________

| Condition | Attempt | Marked? (Y/N) | det_score | TTFA (sec) |
|---|---|---|---|---|
| A — Fluorescent | 1 | | | |
| A — Fluorescent | 2 | | | |
| A — Fluorescent | 3 | | | |
| A — Fluorescent | 4 | | | |
| A — Fluorescent | 5 | | | |
| B — Dim light | 1 | | | |
| B — Dim light | 2 | | | |
| B — Dim light | 3 | | | |
| B — Dim light | 4 | | | |
| B — Dim light | 5 | | | |
| C — Side lamp | 1 | | | |
| C — Side lamp | 2 | | | |
| C — Side lamp | 3 | | | |
| C — Side lamp | 4 | | | |
| C — Side lamp | 5 | | | |
| D — Backlit | 1 | | | |
| D — Backlit | 2 | | | |
| D — Backlit | 3 | | | |
| D — Backlit | 4 | | | |
| D — Backlit | 5 | | | |
| E — Mixed | 1 | | | |
| E — Mixed | 2 | | | |
| E — Mixed | 3 | | | |
| E — Mixed | 4 | | | |
| E — Mixed | 5 | | | |

**TAR per lighting condition:**

| Condition | Marked / 5 | TAR (%) | Avg det_score |
|---|---|---|---|
| A — Fluorescent (baseline) | /5 | % | |
| B — Dim | /5 | % | |
| C — Side lamp | /5 | % | |
| D — Backlit | /5 | % | |
| E — Mixed | /5 | % | |

**Notes:** _______________________________________________

---

## Scenario 4 — Appearance Variation Test

**Objective:** Test whether accessories or appearance changes affect recognition accuracy.  
**People needed:** 1 registered subject (registered WITHOUT accessories) + 1 tester  
**Time estimate:** 20 minutes  
**Fixed:** 1.5 m distance, 0° angle, standard lighting

### Procedure
1. Subject was registered without glasses, hat, or mask
2. For each variation, subject puts on/changes the item
3. Stand at 1.5 m, face camera, wait up to 10 seconds
4. Record result (5 attempts per variation)

### Result Table — Scenario 4

Subject ID: _______________ | Subject Name: _______________

| Variation | Attempt | Marked? (Y/N) | Notes |
|---|---|---|---|
| No accessory (baseline) | 1 | | |
| No accessory (baseline) | 2 | | |
| No accessory (baseline) | 3 | | |
| No accessory (baseline) | 4 | | |
| No accessory (baseline) | 5 | | |
| Eyeglasses | 1 | | |
| Eyeglasses | 2 | | |
| Eyeglasses | 3 | | |
| Eyeglasses | 4 | | |
| Eyeglasses | 5 | | |
| Cap / hat (low brim) | 1 | | |
| Cap / hat (low brim) | 2 | | |
| Cap / hat (low brim) | 3 | | |
| Cap / hat (low brim) | 4 | | |
| Cap / hat (low brim) | 5 | | |
| Sunglasses | 1 | | |
| Sunglasses | 2 | | |
| Sunglasses | 3 | | |
| Sunglasses | 4 | | |
| Sunglasses | 5 | | |
| Face mask (nose/mouth covered) | 1 | | |
| Face mask (nose/mouth covered) | 2 | | |
| Face mask (nose/mouth covered) | 3 | | |
| Face mask (nose/mouth covered) | 4 | | |
| Face mask (nose/mouth covered) | 5 | | |

**TAR per variation:**

| Variation | Marked / 5 | TAR (%) |
|---|---|---|
| No accessory (baseline) | /5 | % |
| Eyeglasses | /5 | % |
| Cap / hat | /5 | % |
| Sunglasses | /5 | % |
| Face mask | /5 | % |

**Notes:** _______________________________________________

---

## Scenario 5 — Walking Entry Simulation

**Objective:** Test whether the system can mark attendance as a student walks through the camera view.  
**People needed:** 1 registered subject + 1 tester  
**Time estimate:** 20 minutes

### Setup
- Mark a **walk path** of 4 m length in front of the camera
- The subject starts outside camera view (4 m away) and walks toward the entry door
- Camera is positioned at the door, aimed at people approaching it
- Tester watches screen and records if attendance is marked while subject walks

### Walk Speeds

| Speed Label | Approximate pace | Steps per second |
|---|---|---|
| Slow | 0.5 m/s | ~0.7 steps/sec |
| Normal | 1.2 m/s | ~1.5 steps/sec |
| Fast | 2.0 m/s | ~2.5 steps/sec |

### Result Table — Scenario 5

Subject ID: _______________ | Subject Name: _______________

| Walk Speed | Attempt | Marked? (Y/N) | TTFA (sec) | Notes |
|---|---|---|---|---|
| Stopped (standing) | 1 | | | |
| Stopped (standing) | 2 | | | |
| Stopped (standing) | 3 | | | |
| Slow walk | 1 | | | |
| Slow walk | 2 | | | |
| Slow walk | 3 | | | |
| Normal walk | 1 | | | |
| Normal walk | 2 | | | |
| Normal walk | 3 | | | |
| Fast walk | 1 | | | |
| Fast walk | 2 | | | |
| Fast walk | 3 | | | |

**TAR per walking speed:**

| Speed | Marked / 3 | TAR (%) |
|---|---|---|
| Stopped | /3 | % |
| Slow | /3 | % |
| Normal | /3 | % |
| Fast | /3 | % |

**Notes:** _______________________________________________

---

## Scenario 6 — Multiple Subjects Simultaneously

**Objective:** Test that the system correctly identifies and marks all students in the same frame at the same time.  
**People needed:** 3–5 registered subjects + 1 tester  
**Time estimate:** 20 minutes

### Procedure
1. All subjects stand together in front of the camera at 1.5–2.0 m distance
2. All face the camera at 0°
3. Wait 15 seconds (longer than REQUIRED_FRAMES at 30fps = 3.3s)
4. Tester checks attendance log: how many were marked, who was missed
5. Repeat 3 times

### Result Table — Scenario 6

| Run | Total Subjects | Subjects Marked | Subjects Missed | Notes (who was missed, why) |
|---|---|---|---|---|
| 1 | | | | |
| 2 | | | | |
| 3 | | | | |

**Group recognition rate:** ___ / ___ total subjects marked (across all 3 runs)

**Notes:** _______________________________________________

---

## Scenario 7 — Impostor Test (False Accept Rate)

**Objective:** Measure how often the system wrongly accepts an unregistered person.  
**This is the most critical security test.**  
**People needed:** 3–5 people confirmed NOT in the database + 1 tester  
**Time estimate:** 20 minutes  
**Fixed:** 1.5 m, 0°, standard lighting

### Procedure
1. Confirm with tester that impostors are NOT enrolled (check Students page on dashboard)
2. Each impostor stands at 1.5 m, faces camera, waits 10 seconds
3. Record: did the system try to match them? Was anyone accepted?
4. Do 5 attempts per impostor

### Result Table — Scenario 7

| Impostor ID | Attempt | Wrongly Accepted? (Y/N) | Matched to which student? | Distance shown |
|---|---|---|---|---|
| Impostor 1 | 1 | | | |
| Impostor 1 | 2 | | | |
| Impostor 1 | 3 | | | |
| Impostor 1 | 4 | | | |
| Impostor 1 | 5 | | | |
| Impostor 2 | 1 | | | |
| Impostor 2 | 2 | | | |
| Impostor 2 | 3 | | | |
| Impostor 2 | 4 | | | |
| Impostor 2 | 5 | | | |
| Impostor 3 | 1 | | | |
| Impostor 3 | 2 | | | |
| Impostor 3 | 3 | | | |
| Impostor 3 | 4 | | | |
| Impostor 3 | 5 | | | |

**False Accept Rate (FAR):**
- Total impostor attempts: ___ × 5 = ___
- Total wrongly accepted: ___
- **FAR = wrongly accepted / total attempts = ___ %**

**Target FAR:** 0% at threshold 0.40  
**Notes:** _______________________________________________

---

## Scenario 8 — Anti-Spoofing Test (Printed Photo)

**Objective:** Test that YOLO correctly blocks a printed photograph.  
**People needed:** 1 tester (can be done alone)  
**Time estimate:** 15 minutes

### Materials
- A4-sized printed colour photo of a registered student (print clearly, full face)
- A smaller A5-sized photo of the same student
- Optional: framed photo or photo in a plastic sleeve

### Procedure
1. Hold the printed photo at 1.5 m distance, facing the camera
2. Hold it steady for 10 seconds
3. Observe: does the system show a **RED box** labelled "CHEAT DETECTED"?
4. Was attendance wrongly marked?
5. Repeat at different angles (tilt photo 15°, 30°)

### Result Table — Scenario 8

| Test | Paper Size | Angle | Spoof Detected (Y/N) | RED box shown? | Attendance marked? |
|---|---|---|---|---|---|
| A4 photo, straight | A4 | 0° | | | |
| A4 photo, tilted | A4 | 15° | | | |
| A4 photo, steep tilt | A4 | 30° | | | |
| A5 small photo | A5 | 0° | | | |
| Photo very close (0.5m) | A4 | 0° | | | |
| Photo far away (2.5m) | A4 | 0° | | | |

**Spoof block rate (printed photo):** ___ / 6 blocked = ___ %  
**Notes:** _______________________________________________

---

## Scenario 9 — Anti-Spoofing Test (Digital Screen)

**Objective:** Test that YOLO correctly blocks a face displayed on a phone or laptop screen.  
**People needed:** 1 tester (can be done alone)  
**Time estimate:** 15 minutes

### Materials
- Smartphone displaying a full-screen photo of a registered student
- Laptop displaying the same photo
- Optional: video of the student playing on screen

### Result Table — Scenario 9

| Test | Device | Screen Size | Spoof Detected (Y/N) | Attendance marked? |
|---|---|---|---|---|
| Phone — photo | Smartphone | ~6 inch | | |
| Phone — video | Smartphone | ~6 inch | | |
| Laptop — photo | Laptop | ~15 inch | | |
| Laptop — video | Laptop | ~15 inch | | |
| Phone very close (0.5m) | Smartphone | ~6 inch | | |
| Phone far away (2.5m) | Smartphone | ~6 inch | | |

**Spoof block rate (screen):** ___ / 6 blocked = ___ %  
**Notes:** _______________________________________________

---

## Scenario 10 — Real Student + Spoof Side by Side

**Objective:** Test that spoof detection does not block a genuine student standing next to a spoofed face.  
**People needed:** 1 registered subject + 1 tester holding a printed photo  
**Time estimate:** 10 minutes

### Procedure
1. Registered student stands at 1.5 m, 0°
2. Tester stands next to the student holding a printed A4 photo of a different registered student
3. Both are in frame at the same time
4. Observe: printed photo should get RED box, real student should get GREEN box and be marked

### Result Table — Scenario 10

| Attempt | Real student marked? | Printed photo blocked? | Both correct? |
|---|---|---|---|
| 1 | | | |
| 2 | | | |
| 3 | | | |

**Notes:** _______________________________________________

---

## Final Summary Table

Fill this after all scenarios are complete:

| Scenario | TAR / Result | Target | Pass / Fail |
|---|---|---|---|
| 1 — Distance (at 1.5 m) | % | ≥ 90% | |
| 1 — Distance (at 2.5 m) | % | ≥ 70% | |
| 2 — Pose (0°) | % | ≥ 95% | |
| 2 — Pose (30°) | % | ≥ 70% | |
| 3 — Lighting (fluorescent) | % | ≥ 95% | |
| 3 — Lighting (dim) | % | ≥ 75% | |
| 3 — Lighting (backlit) | % | ≥ 60% | |
| 4 — Eyeglasses | % | ≥ 80% | |
| 4 — Face mask | % | N/A (not designed for masks) | |
| 5 — Walking (normal pace) | % | ≥ 70% | |
| 6 — Group recognition | % | ≥ 80% | |
| 7 — Impostor FAR | % | 0% | |
| 8 — Printed photo blocked | % | 100% | |
| 9 — Screen display blocked | % | 100% | |
| 10 — Real + spoof side by side | Pass/Fail | Pass | |

---

## Overall Metrics Calculation

After all tests, calculate:

```
Total genuine attempts  = sum of all Y/N attempts in Scenarios 1–6
Total marked correctly  = count of "Y" in those scenarios

TAR (True Accept Rate)  = marked correctly / total genuine attempts × 100%

Total impostor attempts = Scenario 7 total attempts
Total wrongly accepted  = Scenario 7 "Y" count

FAR (False Accept Rate) = wrongly accepted / total impostor attempts × 100%
FRR (False Reject Rate) = 100% − TAR

Spoof Block Rate        = (Scenario 8 + Scenario 9 blocked) / total spoof attempts × 100%

Average TTFA            = average of all TTFA values recorded across Scenarios 1, 2, 5
```

---

## Tester Notes / Observations

Use this space to write any observations during testing:

_______________________________________________  
_______________________________________________  
_______________________________________________  
_______________________________________________  
_______________________________________________  
_______________________________________________  
_______________________________________________  
_______________________________________________  

---

*Document version: 1.0 — 2026-06-14*  
*System threshold: SIMILARITY_THRESHOLD=0.40 · REQUIRED_FRAMES=100 · DET_THRESH=0.65*
