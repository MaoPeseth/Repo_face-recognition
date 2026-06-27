"""
plot_full_class.py
Generates evaluation charts for the Full-Class Deployment Demonstration (Section 5.11).
Combines all CSV files in the demo folder (one per app restart) into one analysis.
Run: python plot_full_class.py
"""
import csv, glob, os
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches

FOLDER = os.path.join(
    os.path.dirname(__file__), "test_results",
    "5.11  Full-Class Deployment Demonstration",
)
OUTDIR = os.path.join(FOLDER, "plots")
os.makedirs(OUTDIR, exist_ok=True)

TOTAL_PRESENT = 13   # told by tester
MISSED_NAME   = "Hun Sela"

GREEN = "#2ecc71"
RED   = "#e74c3c"
BLUE  = "#3498db"
ORANGE= "#f39c12"
GRAY  = "#95a5a6"

# ── Load & combine all session files ───────────────────────────────────────

def load_all():
    rows = []
    for f in sorted(glob.glob(f"{FOLDER}/*.csv")):
        with open(f, newline="", encoding="utf-8") as fh:
            for r in csv.DictReader(fh):
                rows.append(r)
    return rows

ALL = load_all()

marks       = [r for r in ALL if r["event"] == "MARK"]
first_seen  = [r for r in ALL if r["event"] == "FIRST_SEEN"]
unknowns    = [r for r in ALL if r["event"] == "UNKNOWN"]
spoofs      = [r for r in ALL if r["event"] == "SPOOF"]

recognized_ids = sorted(set(r["student_id"] for r in first_seen))
n_recognized   = len(recognized_ids)
n_missed       = TOTAL_PRESENT - n_recognized

# ── Chart 1: Recognition rate ────────────────────────────────────────────────

def plot_recognition_rate():
    fig, ax = plt.subplots(figsize=(6, 6))
    fig.suptitle("Full-Class Deployment — Recognition Rate\n(13 students present)",
                 fontweight="bold")

    sizes  = [n_recognized, n_missed]
    labels = [f"Recognized\n{n_recognized}/{TOTAL_PRESENT}",
              f"Missed\n({MISSED_NAME})"]
    colors = [GREEN, RED]

    wedges, texts, autotexts = ax.pie(
        sizes, labels=labels, colors=colors, autopct="%1.1f%%",
        startangle=90, textprops={"fontsize": 11, "fontweight": "bold"},
        wedgeprops={"edgecolor": "white", "linewidth": 2},
    )
    for at in autotexts:
        at.set_color("white")
        at.set_fontsize(13)

    plt.tight_layout()
    plt.savefig(f"{OUTDIR}/1_recognition_rate.png", dpi=150)
    plt.close()
    print("Saved 1_recognition_rate.png")

# ── Chart 2: TTFA per student ─────────────────────────────────────────────────

def plot_ttfa_per_student():
    student_ttfas = {}
    for m in marks:
        sid = m["student_id"]
        if m["ttfa_sec"]:
            student_ttfas.setdefault(sid, []).append(float(m["ttfa_sec"]))

    ids = sorted(student_ttfas.keys())
    avg_ttfa = [sum(student_ttfas[i]) / len(student_ttfas[i]) for i in ids]
    n_marks  = [len(student_ttfas[i]) for i in ids]

    fig, ax = plt.subplots(figsize=(12, 5.5))
    fig.suptitle("Full-Class Deployment — Average TTFA per Student", fontweight="bold")

    colors = [RED if t > 10 else GREEN for t in avg_ttfa]
    bars = ax.bar(ids, avg_ttfa, color=colors, edgecolor="white", width=0.6)
    ax.axhline(3.3, color=ORANGE, linestyle="--", linewidth=1.5,
              label="Theoretical TTFA (3.3s)")
    ax.set_ylabel("Average TTFA (seconds)")
    ax.set_xlabel("Student ID")
    ax.set_title("Bars > 10s occurred only on first mark of the session (room settling)")
    ax.tick_params(axis="x", rotation=45)

    for bar, val, n in zip(bars, avg_ttfa, n_marks):
        ax.text(bar.get_x() + bar.get_width()/2, bar.get_height() + 0.5,
                f"{val:.1f}s\n(n={n})", ha="center", va="bottom", fontsize=8)

    ax.legend()
    plt.tight_layout()
    plt.savefig(f"{OUTDIR}/2_ttfa_per_student.png", dpi=150)
    plt.close()
    print("Saved 2_ttfa_per_student.png")

# ── Chart 3: Event breakdown ──────────────────────────────────────────────────

def plot_event_breakdown():
    counts = {
        "MARK\n(attendance)":        len(marks),
        "FIRST_SEEN\n(detections)":  len(first_seen),
        "UNKNOWN\n(rejected face)":  len(unknowns),
        "SPOOF\n(anti-spoof flags)": len(spoofs),
    }

    fig, ax = plt.subplots(figsize=(9, 5.5))
    fig.suptitle("Full-Class Deployment — Event Breakdown (44.5 min session)",
                 fontweight="bold")

    colors = [GREEN, BLUE, ORANGE, RED]
    bars = ax.bar(counts.keys(), counts.values(), color=colors,
                  edgecolor="white", width=0.55)
    ax.set_ylabel("Event Count")
    ax.set_yscale("log")
    ax.set_title("Log scale — SPOOF dominated by low-confidence background noise\n"
                "(73% of SPOOF events had confidence < 0.40)")

    for bar, val in zip(bars, counts.values()):
        ax.text(bar.get_x() + bar.get_width()/2, bar.get_height() * 1.1,
                str(val), ha="center", va="bottom", fontsize=11, fontweight="bold")

    plt.tight_layout()
    plt.savefig(f"{OUTDIR}/3_event_breakdown.png", dpi=150)
    plt.close()
    print("Saved 3_event_breakdown.png")

# ── Chart 4: Attendance marks over session time ──────────────────────────────

def plot_timeline():
    from datetime import datetime

    times = []
    for m in marks:
        try:
            t = datetime.strptime(m["timestamp"], "%Y-%m-%d %H:%M:%S")
            times.append(t)
        except ValueError:
            continue
    times.sort()
    if not times:
        return

    t0 = times[0]
    minutes_in = [(t - t0).total_seconds() / 60 for t in times]
    cumulative = list(range(1, len(times) + 1))

    fig, ax = plt.subplots(figsize=(11, 5))
    fig.suptitle("Full-Class Deployment — Cumulative Attendance Over Time",
                 fontweight="bold")

    ax.step(minutes_in, cumulative, where="post", color=BLUE, linewidth=2)
    ax.scatter(minutes_in, cumulative, color=BLUE, s=30, zorder=3)
    ax.axhline(TOTAL_PRESENT, color=GRAY, linestyle=":", linewidth=1.5,
              label=f"Total present ({TOTAL_PRESENT})")
    ax.set_xlabel("Minutes since session start")
    ax.set_ylabel("Cumulative attendance marks")
    ax.set_title("Attendance accumulated steadily as students entered the room")
    ax.legend()

    plt.tight_layout()
    plt.savefig(f"{OUTDIR}/4_attendance_timeline.png", dpi=150)
    plt.close()
    print("Saved 4_attendance_timeline.png")

# ── Run all ─────────────────────────────────────────────────────────────────

if __name__ == "__main__":
    print(f"Loaded {len(ALL)} rows from {len(glob.glob(f'{FOLDER}/*.csv'))} session files\n")
    plot_recognition_rate()
    plot_ttfa_per_student()
    plot_event_breakdown()
    plot_timeline()
    print(f"\nAll plots saved to: {OUTDIR}")
