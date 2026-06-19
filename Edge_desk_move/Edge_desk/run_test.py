"""
run_test.py
Simple test launcher for FaceTrack evaluation.

Instead of manually setting environment variables,
just run this script and answer the questions.

Usage:
    python run_test.py
"""

import os
import sys
import subprocess
import csv
import glob
from datetime import datetime

PYTHON = sys.executable
APP    = os.path.join(os.path.dirname(__file__), "edge_app.py")

# ── Scenario menu ─────────────────────────────────────────────────────────────

SCENARIOS = {
    "1": {
        "name": "Camera Distance Test",
        "question": "Which distance are you testing?",
        "conditions": {
            "1": ("1.0m",  "Subject stands at 1.0 m tape mark"),
            "2": ("1.5m",  "Subject stands at 1.5 m tape mark"),
            "3": ("2.0m",  "Subject stands at 2.0 m tape mark"),
            "4": ("2.5m",  "Subject stands at 2.5 m tape mark"),
            "5": ("3.0m",  "Subject stands at 3.0 m tape mark"),
        },
    },
    "2": {
        "name": "Head Pose / Angle Test",
        "question": "Which head angle are you testing?  [FIXED distance: 1.5 m]",
        "conditions": {
            "1": ("0deg",      "[1.5m] Subject faces straight at camera (0°)"),
            "2": ("15L",       "[1.5m] Subject turns head 15° to the LEFT"),
            "3": ("30L",       "[1.5m] Subject turns head 30° to the LEFT"),
            "4": ("45L",       "[1.5m] Subject turns head 45° to the LEFT"),
            "5": ("15R",       "[1.5m] Subject turns head 15° to the RIGHT"),
            "6": ("30R",       "[1.5m] Subject turns head 30° to the RIGHT"),
            "7": ("45R",       "[1.5m] Subject turns head 45° to the RIGHT"),
            "8": ("up20",      "[1.5m] Subject looks UP (+20°)"),
            "9": ("down20",    "[1.5m] Subject looks DOWN (-20°)"),
        },
    },
    "3": {
        "name": "Lighting Condition Test",
        "question": "Which lighting condition?",
        "conditions": {
            "1": ("lightA_fluorescent", "All ceiling lights ON (baseline)"),
            "2": ("lightB_dim",         "Dim light — turn off 1-2 ceiling lights"),
            "3": ("lightC_sidelamp",    "Side lamp pointing at subject's face"),
            "4": ("lightD_backlit",     "Light or window directly BEHIND subject"),
            "5": ("lightE_mixed",       "Some lights on, some off (partial shadow)"),
        },
    },
    "4": {
        "name": "Appearance Variation Test",
        "question": "Which appearance variation?",
        "conditions": {
            "1": ("normal",     "No accessory (baseline)"),
            "2": ("glasses",    "Subject wearing eyeglasses"),
            "3": ("cap",        "Subject wearing cap or hat"),
            "4": ("sunglasses", "Subject wearing sunglasses"),
            "5": ("mask",       "Subject wearing face mask"),
        },
    },
    "5": {
        "name": "Walking Entry Test",
        "question": "Which walking speed?",
        "conditions": {
            "1": ("stopped",     "Subject stands still (no walking)"),
            "2": ("slow_walk",   "Subject walks slowly (0.5 m/s)"),
            "3": ("normal_walk", "Subject walks at normal pace (1.2 m/s)"),
            "4": ("fast_walk",   "Subject walks quickly (2.0 m/s)"),
        },
    },
    "6": {
        "name": "Multiple Subjects Simultaneously",
        "question": "How many subjects in frame?",
        "conditions": {
            "1": ("group_run1", "Run 1 — all subjects enter together"),
            "2": ("group_run2", "Run 2 — all subjects enter together"),
            "3": ("group_run3", "Run 3 — all subjects enter together"),
            "4": ("group_run4", "Run 4 — all subjects enter together"),
        },
    },
    "7": {
        "name": "Impostor / False Accept Rate Test",
        "question": "Which impostor?",
        "conditions": {
            "1": ("impostor1", "Impostor 1 (NOT registered)"),
            "2": ("impostor2", "Impostor 2 (NOT registered)"),
            "3": ("impostor3", "Impostor 3 (NOT registered)"),
            "4": ("impostor4", "Impostor 4 (NOT registered)"),
            "5": ("impostor5", "Impostor 5 (NOT registered)"),
        },
    },
    "8": {
        "name": "Anti-Spoofing: Printed Photo",
        "question": "Which printed photo test?",
        "conditions": {
            "1": ("photo_A4_straight", "A4 photo held straight at 1.5 m"),
            "2": ("photo_A4_tilt15",   "A4 photo tilted 15°"),
            "3": ("photo_A4_tilt30",   "A4 photo tilted 30°"),
            "4": ("photo_A5",          "A5 small photo at 1.5 m"),
            "5": ("photo_close",       "A4 photo very close (0.5 m)"),
            "6": ("photo_far",         "A4 photo far away (2.5 m)"),
        },
    },
    "9": {
        "name": "Anti-Spoofing: Screen Display",
        "question": "Which screen test?",
        "conditions": {
            "1": ("screen_phone_photo",   "Phone screen — photo"),
            "2": ("screen_phone_video",   "Phone screen — video"),
            "3": ("screen_laptop_photo",  "Laptop screen — photo"),
            "4": ("screen_laptop_video",  "Laptop screen — video"),
        },
    },
    "10": {
        "name": "Real Subject + Spoof Side by Side",
        "question": "Which run?",
        "conditions": {
            "1": ("realspoof_run1", "Run 1"),
            "2": ("realspoof_run2", "Run 2"),
            "3": ("realspoof_run3", "Run 3"),
        },
    },
}


def divider(char="─", width=52):
    print(char * width)


def show_header(scenario_num, scenario_name, condition_label, condition_desc):
    print()
    divider("═")
    print(f"  SCENARIO {scenario_num} — {scenario_name}")
    print(f"  Condition : {condition_label}")
    print(f"  Detail    : {condition_desc}")
    print(f"  Started   : {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    divider("═")
    print()


def summarize_csv(label: str):
    """Print a quick result summary from the most recent CSV file."""
    files = sorted(glob.glob(
        os.path.join(os.path.dirname(__file__), "test_results", "*.csv")
    ))
    if not files:
        return

    latest = files[-1]
    marks    = 0
    unknowns = 0
    spoofs   = 0
    ttfas    = []

    with open(latest, newline="", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            if row["scenario"] != label:
                continue
            if row["event"] == "MARK":
                marks += 1
                if row["ttfa_sec"]:
                    ttfas.append(float(row["ttfa_sec"]))
            elif row["event"] == "UNKNOWN":
                unknowns += 1
            elif row["event"] == "SPOOF":
                spoofs += 1

    print()
    divider()
    print(f"  RESULT SUMMARY — {label}")
    divider()
    print(f"  Attendances marked  : {marks}")
    print(f"  Unknown faces seen  : {unknowns}")
    print(f"  Spoof detections    : {spoofs}")
    if ttfas:
        print(f"  Avg TTFA            : {sum(ttfas)/len(ttfas):.2f} sec")
        print(f"  Fastest TTFA        : {min(ttfas):.2f} sec")
    print(f"  CSV file            : {os.path.basename(latest)}")
    divider()
    print()


def main():
    os.system("cls" if os.name == "nt" else "clear")

    print()
    divider("═")
    print("       FACETRACK — TEST RUNNER")
    print("       Face Recognition Evaluation")
    divider("═")
    print()
    print("  Available scenarios:")
    print()
    for num, s in SCENARIOS.items():
        print(f"    [{num:>2}]  {s['name']}")
    print()

    # Select scenario
    while True:
        choice = input("  Enter scenario number (1–10): ").strip()
        if choice in SCENARIOS:
            break
        print("  Invalid — enter a number from 1 to 10.")

    scenario = SCENARIOS[choice]
    print()
    print(f"  {scenario['question']}")
    print()
    for num, (label, desc) in scenario["conditions"].items():
        print(f"    [{num}]  {desc}")
    print()

    # Select condition
    while True:
        cond = input("  Enter condition number: ").strip()
        if cond in scenario["conditions"]:
            break
        print(f"  Invalid — enter a number from 1 to {len(scenario['conditions'])}.")

    cond_label, cond_desc = scenario["conditions"][cond]
    full_label = f"S{choice}_{cond_label}"

    # Show what's about to run
    show_header(choice, scenario["name"], full_label, cond_desc)

    input("  Press ENTER when you are ready to start the camera app ...")
    print()
    print("  Starting Edge app — close the window when the attempt is done.")
    print()

    # Set env var and launch app
    env = os.environ.copy()
    env["TEST_SCENARIO"] = full_label
    env["TEST_MODE"]     = "true"

    subprocess.run([PYTHON, APP], env=env)

    # Show summary after app closes
    print()
    print("  App closed.")
    summarize_csv(full_label)

    again = input("  Run another attempt for this same condition? (y/n): ").strip().lower()
    if again == "y":
        main()


if __name__ == "__main__":
    main()
