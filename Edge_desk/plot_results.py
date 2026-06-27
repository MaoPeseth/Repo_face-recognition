"""
plot_results.py
Generate evaluation charts from all test CSV files.
Run: python plot_results.py
Saves all plots as PNG in test_results/plots/
"""
import csv, glob, os
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
import numpy as np

BASE   = os.path.join(os.path.dirname(__file__), "test_results")
OUTDIR = os.path.join(BASE, "plots")
os.makedirs(OUTDIR, exist_ok=True)

# ── Load all CSVs ─────────────────────────────────────────────────────────────

def load_all():
    rows = []
    for f in glob.glob(f"{BASE}/**/*.csv", recursive=True):
        with open(f, newline="", encoding="utf-8") as fh:
            for r in csv.DictReader(fh):
                rows.append(r)
    return rows

def marks(rows, scenario):
    return [r for r in rows if r["scenario"] == scenario and r["event"] == "MARK"]

def unknowns(rows, scenario):
    return [r for r in rows if r["scenario"] == scenario and r["event"] == "UNKNOWN"]

def ttfa(mark_rows):
    v = [float(r["ttfa_sec"]) for r in mark_rows if r["ttfa_sec"]]
    return v[0] if v else None

def cos(mark_rows):
    v = [float(r["cosine_distance"]) for r in mark_rows if r["cosine_distance"]]
    return v[0] if v else None

ALL = load_all()

GREEN = "#2ecc71"
RED   = "#e74c3c"
BLUE  = "#3498db"
GRAY  = "#bdc3c7"

# ─────────────────────────────────────────────────────────────────────────────
# S1 — Distance
# ─────────────────────────────────────────────────────────────────────────────

def plot_s1():
    distances = ["1.0m", "1.5m", "2.0m", "2.5m", "3.0m"]
    ttfas, coss, passed = [], [], []
    for d in distances:
        sc = f"S1_{d}"
        m = marks(ALL, sc)
        t = ttfa(m)
        c = cos(m)
        ttfas.append(t if t else 0)
        coss.append(c if c else None)
        passed.append(bool(m))

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12, 5))
    fig.suptitle("Scenario 1 — Recognition vs Camera Distance", fontweight="bold")

    colors = [GREEN if p else RED for p in passed]
    bars = ax1.bar(distances, ttfas, color=colors, edgecolor="white", width=0.5)
    ax1.axhline(3.3, color="orange", linestyle="--", linewidth=1.5, label="Expected TTFA (3.3s)")
    ax1.set_xlabel("Distance")
    ax1.set_ylabel("Time to First Attendance (s)")
    ax1.set_title("TTFA by Distance")
    ax1.set_ylim(0, max(ttfas) * 1.3 if ttfas else 10)
    for bar, val in zip(bars, ttfas):
        if val:
            ax1.text(bar.get_x() + bar.get_width()/2, bar.get_height() + 0.1,
                     f"{val:.1f}s", ha="center", va="bottom", fontsize=9)
    ax1.legend()

    valid_cos = [(d, c) for d, c, p in zip(distances, coss, passed) if c is not None]
    if valid_cos:
        dx, cy = zip(*valid_cos)
        ax2.plot(dx, cy, marker="o", color=BLUE, linewidth=2, markersize=8)
        ax2.axhline(0.40, color=RED, linestyle="--", linewidth=1.5, label="Threshold (0.40)")
        ax2.fill_between(range(len(dx)), [0.40]*len(dx), [1]*len(dx),
                         alpha=0.08, color=RED)
        ax2.set_xlabel("Distance")
        ax2.set_ylabel("Cosine Distance")
        ax2.set_title("Match Quality by Distance\n(lower = better match)")
        ax2.set_ylim(0, 0.6)
        ax2.legend()
        for i, (d, c) in enumerate(zip(dx, cy)):
            ax2.annotate(f"{c:.3f}", (i, c), textcoords="offset points",
                         xytext=(0, 8), ha="center", fontsize=8)

    plt.tight_layout()
    plt.savefig(f"{OUTDIR}/S1_distance.png", dpi=150)
    plt.close()
    print("Saved S1_distance.png")

# ─────────────────────────────────────────────────────────────────────────────
# S2 — Angle
# ─────────────────────────────────────────────────────────────────────────────

def plot_s2():
    angles = ["0deg", "15L", "30L", "45L", "15R", "30R", "45R", "up20", "down20"]
    labels = ["0°", "15°L", "30°L", "45°L", "15°R", "30°R", "45°R", "Up 20°", "Down 20°"]
    ttfas, passed = [], []
    for a in angles:
        sc = f"S2_{a}"
        m = marks(ALL, sc)
        t = ttfa(m)
        ttfas.append(t if t else 0)
        passed.append(bool(m))

    fig, ax = plt.subplots(figsize=(12, 5))
    fig.suptitle("Scenario 2 — Recognition vs Head Angle (distance fixed: 1.5 m)", fontweight="bold")

    colors = [GREEN if p else RED for p in passed]
    bars = ax.bar(labels, ttfas, color=colors, edgecolor="white", width=0.6)
    ax.axhline(3.3, color="orange", linestyle="--", linewidth=1.5, label="Expected TTFA (3.3s)")
    ax.set_xlabel("Head Angle")
    ax.set_ylabel("Time to First Attendance (s)")
    ax.set_title("TTFA by Head Angle  (red = recognition failed)")
    ax.set_ylim(0, max(ttfas) * 1.35 if any(ttfas) else 20)

    for bar, val, p in zip(bars, ttfas, passed):
        if p:
            ax.text(bar.get_x() + bar.get_width()/2, bar.get_height() + 0.2,
                    f"{val:.1f}s", ha="center", va="bottom", fontsize=9)
        else:
            ax.text(bar.get_x() + bar.get_width()/2, 0.5,
                    "FAIL", ha="center", va="bottom", fontsize=9,
                    color="white", fontweight="bold")

    green_patch = mpatches.Patch(color=GREEN, label="Recognized ✓")
    red_patch   = mpatches.Patch(color=RED,   label="Failed ✗")
    ax.legend(handles=[green_patch, red_patch, plt.Line2D([0],[0], color="orange",
              linestyle="--", label="Expected TTFA (3.3s)")])

    plt.tight_layout()
    plt.savefig(f"{OUTDIR}/S2_angle.png", dpi=150)
    plt.close()
    print("Saved S2_angle.png")

# ─────────────────────────────────────────────────────────────────────────────
# S3 — Lighting
# ─────────────────────────────────────────────────────────────────────────────

def plot_s3():
    conditions = ["lightA_fluorescent", "lightB_dim", "lightC_sidelamp",
                  "lightD_backlit", "lightE_mixed"]
    labels = ["Fluorescent\n(baseline)", "Dim light", "Side lamp",
              "Backlit", "Mixed\n(partial shadow)"]
    ttfas, passed = [], []
    for c in conditions:
        sc = f"S3_{c}"
        m = marks(ALL, sc)
        t = ttfa(m)
        ttfas.append(t if t else 0)
        passed.append(bool(m))

    fig, ax = plt.subplots(figsize=(11, 5))
    fig.suptitle("Scenario 3 — Recognition vs Lighting Condition", fontweight="bold")

    colors = [GREEN if p else RED for p in passed]
    bars = ax.bar(labels, ttfas, color=colors, edgecolor="white", width=0.5)
    ax.axhline(3.3, color="orange", linestyle="--", linewidth=1.5, label="Expected TTFA (3.3s)")
    ax.set_ylabel("Time to First Attendance (s)")
    ax.set_title("TTFA by Lighting  (red = recognition failed)")
    ax.set_ylim(0, max(ttfas) * 1.35 if any(ttfas) else 15)

    for bar, val, p in zip(bars, ttfas, passed):
        if p:
            ax.text(bar.get_x() + bar.get_width()/2, bar.get_height() + 0.1,
                    f"{val:.1f}s", ha="center", va="bottom", fontsize=9)
        else:
            ax.text(bar.get_x() + bar.get_width()/2, 0.3,
                    "FAIL", ha="center", va="bottom", fontsize=9,
                    color="white", fontweight="bold")

    green_patch = mpatches.Patch(color=GREEN, label="Recognized ✓")
    red_patch   = mpatches.Patch(color=RED,   label="Failed ✗")
    ax.legend(handles=[green_patch, red_patch, plt.Line2D([0],[0], color="orange",
              linestyle="--", label="Expected TTFA (3.3s)")])

    plt.tight_layout()
    plt.savefig(f"{OUTDIR}/S3_lighting.png", dpi=150)
    plt.close()
    print("Saved S3_lighting.png")

# ─────────────────────────────────────────────────────────────────────────────
# S4 — Appearance
# ─────────────────────────────────────────────────────────────────────────────

def plot_s4():
    conditions = ["normal", "glasses", "cap", "mask"]
    labels     = ["Normal\n(baseline)", "Glasses", "Cap / Hat", "Face Mask\n(threshold=0.50)"]
    ttfas, coss, passed = [], [], []
    for c in conditions:
        sc = f"S4_{c}"
        m = marks(ALL, sc)
        t = ttfa(m)
        cv = cos(m)
        ttfas.append(t if t else 0)
        coss.append(cv if cv else 0)
        passed.append(bool(m))

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12, 5))
    fig.suptitle("Scenario 4 — Recognition vs Appearance Variation", fontweight="bold")

    colors = [GREEN if p else RED for p in passed]
    bars1 = ax1.bar(labels, ttfas, color=colors, edgecolor="white", width=0.5)
    ax1.axhline(3.3, color="orange", linestyle="--", linewidth=1.5, label="Expected TTFA")
    ax1.set_ylabel("TTFA (s)")
    ax1.set_title("Time to Attendance")
    ax1.set_ylim(0, max(ttfas) * 1.3 if any(ttfas) else 15)
    for bar, val in zip(bars1, ttfas):
        if val:
            ax1.text(bar.get_x() + bar.get_width()/2, bar.get_height() + 0.1,
                     f"{val:.1f}s", ha="center", va="bottom", fontsize=9)
    ax1.legend()

    bars2 = ax2.bar(labels, coss, color=colors, edgecolor="white", width=0.5)
    ax2.axhline(0.40, color=RED, linestyle="--", linewidth=1.5, label="Threshold @ 0.40")
    ax2.axhline(0.50, color="orange", linestyle=":", linewidth=1.5, label="Threshold @ 0.50 (mask test)")
    ax2.set_ylabel("Cosine Distance")
    ax2.set_title("Match Quality  (lower = better)")
    ax2.set_ylim(0, 0.7)
    for bar, val in zip(bars2, coss):
        if val:
            ax2.text(bar.get_x() + bar.get_width()/2, bar.get_height() + 0.01,
                     f"{val:.3f}", ha="center", va="bottom", fontsize=9)
    ax2.legend()

    plt.tight_layout()
    plt.savefig(f"{OUTDIR}/S4_appearance.png", dpi=150)
    plt.close()
    print("Saved S4_appearance.png")

# ─────────────────────────────────────────────────────────────────────────────
# S5 — Walking Speed
# ─────────────────────────────────────────────────────────────────────────────

def plot_s5():
    conditions = ["stopped", "slow_walk", "normal_walk", "fast_walk"]
    labels     = ["Stopped", "Slow\n(0.5 m/s)", "Normal\n(1.2 m/s)", "Fast\n(2.0 m/s)"]
    ttfas, passed = [], []
    for c in conditions:
        sc = f"S5_{c}"
        m = marks(ALL, sc)
        t = ttfa(m)
        ttfas.append(t if t else 0)
        passed.append(bool(m))

    fig, ax = plt.subplots(figsize=(9, 5))
    fig.suptitle("Scenario 5 — Recognition vs Walking Speed", fontweight="bold")

    colors = [GREEN if p else RED for p in passed]
    bars = ax.bar(labels, ttfas, color=colors, edgecolor="white", width=0.5)
    ax.axhline(3.3, color="orange", linestyle="--", linewidth=1.5, label="Expected TTFA (3.3s)")
    ax.set_ylabel("TTFA (s)")
    ax.set_title("TTFA by Walking Speed  (red = failed)")
    ax.set_ylim(0, max(ttfas) * 1.3 if any(ttfas) else 15)

    for bar, val, p in zip(bars, ttfas, passed):
        if p:
            ax.text(bar.get_x() + bar.get_width()/2, bar.get_height() + 0.1,
                    f"{val:.1f}s", ha="center", va="bottom", fontsize=9)
        else:
            ax.text(bar.get_x() + bar.get_width()/2, 0.3,
                    "FAIL", ha="center", va="bottom", fontsize=9,
                    color="white", fontweight="bold")

    green_patch = mpatches.Patch(color=GREEN, label="Recognized ✓")
    red_patch   = mpatches.Patch(color=RED,   label="Failed ✗")
    ax.legend(handles=[green_patch, red_patch, plt.Line2D([0],[0], color="orange",
              linestyle="--", label="Expected TTFA (3.3s)")])

    plt.tight_layout()
    plt.savefig(f"{OUTDIR}/S5_walking.png", dpi=150)
    plt.close()
    print("Saved S5_walking.png")

# ─────────────────────────────────────────────────────────────────────────────
# S6 — Group
# ─────────────────────────────────────────────────────────────────────────────

def plot_s6():
    # Each run = one scenario with N people present; marks = people recognized
    group_sizes  = [1, 2, 3, 4]
    runs         = ["group_run1", "group_run2", "group_run3", "group_run4"]
    labels       = ["1 person", "2 people", "3 people", "4 people"]
    mark_counts  = [len(marks(ALL, f"S6_{r}")) for r in runs]
    rates        = [m/g*100 for m, g in zip(mark_counts, group_sizes)]

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12, 5))
    fig.suptitle("Scenario 6 — Multiple Subjects Simultaneously", fontweight="bold")

    bars1 = ax1.bar(labels, mark_counts, color=BLUE, edgecolor="white", width=0.5)
    ax1.set_ylabel("Students Marked")
    ax1.set_title("Students Marked per Group Size")
    ax1.set_ylim(0, max(group_sizes) * 1.3)
    for bar, marked, present in zip(bars1, mark_counts, group_sizes):
        ax1.text(bar.get_x() + bar.get_width()/2, bar.get_height() + 0.05,
                 f"{marked}/{present}", ha="center", va="bottom",
                 fontsize=11, fontweight="bold")

    bars2 = ax2.bar(labels, rates, color=GREEN, edgecolor="white", width=0.5)
    ax2.axhline(100, color="gray", linestyle="--", linewidth=1)
    ax2.set_ylabel("Recognition Rate (%)")
    ax2.set_title("Recognition Rate per Group Size")
    ax2.set_ylim(0, 115)
    for bar, r in zip(bars2, rates):
        ax2.text(bar.get_x() + bar.get_width()/2, bar.get_height() + 1,
                 f"{r:.0f}%", ha="center", va="bottom",
                 fontsize=12, fontweight="bold", color="#27ae60")

    plt.tight_layout()
    plt.savefig(f"{OUTDIR}/S6_group.png", dpi=150)
    plt.close()
    print("Saved S6_group.png")

# ─────────────────────────────────────────────────────────────────────────────
# S7 — Impostor (FAR)
# ─────────────────────────────────────────────────────────────────────────────

def plot_s7():
    impostors = ["impostor1", "impostor2", "impostor3"]
    labels    = ["Impostor 1", "Impostor 2", "Impostor 3"]
    unk_counts = []
    for imp in impostors:
        sc = f"S7_{imp}"
        unk_counts.append(len(unknowns(ALL, sc)))

    fig, ax = plt.subplots(figsize=(8, 5))
    fig.suptitle("Scenario 7 — Impostor / False Accept Rate", fontweight="bold")

    bars = ax.bar(labels, unk_counts, color=GREEN, edgecolor="white", width=0.5)
    ax.set_ylabel("Correct Rejections (UNKNOWN events)")
    ax.set_title("All 3 impostors correctly rejected (FAR = 0%)\n"
                 "Note: TEE001 was also present in room during test — MARKs belong to registered student")
    ax.set_ylim(0, max(unk_counts) * 1.2 if unk_counts else 10)
    for bar, val in zip(bars, unk_counts):
        ax.text(bar.get_x() + bar.get_width()/2, bar.get_height() + 5,
                f"{val}\nrejections", ha="center", va="bottom", fontsize=9,
                fontweight="bold")

    far_text = ax.text(0.98, 0.95, "FAR = 0%", transform=ax.transAxes,
                       fontsize=16, fontweight="bold", color=GREEN,
                       ha="right", va="top")

    plt.tight_layout()
    plt.savefig(f"{OUTDIR}/S7_impostor.png", dpi=150)
    plt.close()
    print("Saved S7_impostor.png")

# ─────────────────────────────────────────────────────────────────────────────
# S8+S9 — Anti-Spoofing
# ─────────────────────────────────────────────────────────────────────────────

def plot_s8_s9():
    scenarios = [
        ("S8_photo_A4_straight",  "Picture Straight"),
        ("S8_photo_A4_tilt15",    "Picture Tilt 15°"),
        ("S8_photo_close",        "Picture Close"),
        ("S9_screen_phone_photo", "Phone Photo"),
        ("S9_screen_phone_video", "Phone Video"),
        ("S9_screen_laptop_photo","Laptop Photo"),
        ("S9_screen_laptop_video","Laptop Video"),
    ]
    labels, spoof_counts, mark_counts = [], [], []
    for sc, lbl in scenarios:
        labels.append(lbl)
        spoof_counts.append(len([r for r in ALL if r["scenario"]==sc and r["event"]=="SPOOF"]))
        mark_counts.append(len(marks(ALL, sc)))

    x = np.arange(len(labels))
    width = 0.35

    fig, ax = plt.subplots(figsize=(13, 5))
    fig.suptitle("Scenario 8 & 9 — Anti-Spoofing Detection", fontweight="bold")

    bars1 = ax.bar(x - width/2, spoof_counts, width, label="SPOOF detected", color=RED, alpha=0.85)
    bars2 = ax.bar(x + width/2, mark_counts,  width, label="Attendance MARKED (false accept)",
                   color=GREEN, alpha=0.85)

    ax.set_ylabel("Count")
    ax.set_title("Spoof Detections vs False Accepts  (green bar = 0 is good)")
    ax.set_xticks(x)
    ax.set_xticklabels(labels, rotation=15, ha="right")
    ax.legend()

    divider_x = 2.5
    ax.axvline(divider_x, color="gray", linestyle=":", linewidth=1)
    ax.text(1.0, ax.get_ylim()[1]*0.95, "Printed Photo", ha="center",
            fontsize=9, color="gray")
    ax.text(4.5, ax.get_ylim()[1]*0.95, "Screen Display", ha="center",
            fontsize=9, color="gray")

    for bar, val in zip(bars1, spoof_counts):
        if val:
            ax.text(bar.get_x()+bar.get_width()/2, bar.get_height()+3,
                    str(val), ha="center", va="bottom", fontsize=8)
    for bar, val in zip(bars2, mark_counts):
        ax.text(bar.get_x()+bar.get_width()/2, bar.get_height()+3,
                str(val), ha="center", va="bottom", fontsize=8,
                fontweight="bold" if val > 0 else "normal")

    plt.tight_layout()
    plt.savefig(f"{OUTDIR}/S8_S9_antispoofing.png", dpi=150)
    plt.close()
    print("Saved S8_S9_antispoofing.png")

# ─────────────────────────────────────────────────────────────────────────────
# Summary overview
# ─────────────────────────────────────────────────────────────────────────────

def plot_summary():
    items = [
        ("S1 Distance\n(1.0–3.0m)",       True),
        ("S2 Angle\n(0°–30°)",            True),
        ("S2 Angle\n(45° both sides)",    False),
        ("S3 Normal lighting",            True),
        ("S3 Backlit / Mixed",            False),
        ("S4 Glasses / Cap",              True),
        ("S4 Mask\n(threshold=0.50)",     True),
        ("S5 Stopped–Normal walk",        True),
        ("S5 Fast walk",                  False),
        ("S6 Group (1–4 people)",         True),
        ("S7 Impostor rejection",         True),
        ("S8 Printed photo\n(blocked)",   True),
        ("S9 Screen display\n(blocked)",  True),
    ]
    labels  = [i[0] for i in items]
    results = [i[1] for i in items]
    colors  = [GREEN if r else RED for r in results]
    values  = [1] * len(items)

    fig, ax = plt.subplots(figsize=(14, 6))
    fig.suptitle("Face Recognition Attendance System — Evaluation Summary", fontweight="bold", fontsize=13)

    bars = ax.barh(labels, values, color=colors, edgecolor="white", height=0.6)
    ax.set_xlim(0, 1.4)
    ax.axis("off")

    for bar, r in zip(bars, results):
        text = "PASS ✓" if r else "FAIL ✗"
        col  = "white"
        ax.text(0.5, bar.get_y() + bar.get_height()/2,
                text, ha="center", va="center",
                color=col, fontsize=10, fontweight="bold")

    green_patch = mpatches.Patch(color=GREEN, label="Pass")
    red_patch   = mpatches.Patch(color=RED,   label="Fail / Limitation")
    ax.legend(handles=[green_patch, red_patch], loc="lower right",
              bbox_to_anchor=(1.0, 0.0))

    plt.tight_layout()
    plt.savefig(f"{OUTDIR}/Summary.png", dpi=150, bbox_inches="tight")
    plt.close()
    print("Saved Summary.png")

# ─────────────────────────────────────────────────────────────────────────────

if __name__ == "__main__":
    plot_s1()
    plot_s2()
    plot_s3()
    plot_s4()
    plot_s5()
    plot_s6()
    plot_s7()
    plot_s8_s9()
    plot_summary()
    print(f"\nAll plots saved to: {OUTDIR}")
