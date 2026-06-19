"""
check_camera.py
Run this before testing to measure your USB camera's actual fps and resolution.

Usage:
    python check_camera.py
    python check_camera.py --index 1    (if USB cam is not index 0)
"""

import sys
import time
import cv2


def _open_camera(index: int):
    """Try CAP_MSMF first (faster on Windows), fall back to default."""
    cap = cv2.VideoCapture(index, cv2.CAP_MSMF)
    if cap.isOpened():
        ret, _ = cap.read()
        if ret:
            return cap
        cap.release()

    # fallback — no explicit backend
    cap = cv2.VideoCapture(index)
    return cap


def check(index: int = 0) -> None:
    print(f"\nOpening camera index {index} ...")
    cap = _open_camera(index)

    if not cap.isOpened():
        print(f"[ERROR] Cannot open camera index {index}")
        print("  Try: python check_camera.py --index 1")
        return

    # Warm up: discard first 10 frames (camera needs a moment to stabilise)
    print("Warming up camera (10 frames) ...")
    for _ in range(10):
        cap.read()

    w   = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
    h   = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))

    print(f"\n{'─'*50}")
    print(f"  Camera index   : {index}")
    print(f"  Resolution     : {w} × {h} px")
    print(f"{'─'*50}")

    # Measure actual fps over 5 seconds
    print("\nMeasuring actual FPS over 5 seconds ...")
    frame_count = 0
    t_start = time.time()

    while time.time() - t_start < 5.0:
        ret, _ = cap.read()
        if ret:
            frame_count += 1

    elapsed    = time.time() - t_start
    actual_fps = frame_count / elapsed if elapsed > 0 else 0

    print(f"\n{'─'*50}")
    print(f"  Frames captured  : {frame_count}")
    print(f"  Elapsed          : {elapsed:.2f} sec")
    print(f"  ACTUAL FPS       : {actual_fps:.1f} fps  ← record this")
    print(f"{'─'*50}")

    if actual_fps > 0:
        ttfa = 100 / actual_fps
        print(f"\n  TTFA at {actual_fps:.0f} fps (REQUIRED_FRAMES=100) : {ttfa:.1f} seconds")
    else:
        print("\n  Could not calculate TTFA — no frames received.")

    # Live preview
    print("\nOpening preview window — press Q to close ...")
    while True:
        ret, frame = cap.read()
        if not ret:
            print("[WARN] Frame read failed — check USB connection.")
            break

        cv2.putText(frame, f"{w}x{h}  |  {actual_fps:.1f} fps",
                    (10, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 0), 2)
        if actual_fps > 0:
            cv2.putText(frame, f"TTFA (100 frames): {100/actual_fps:.1f} sec",
                        (10, 60), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 200, 255), 2)

        cv2.imshow(f"Camera {index} — press Q to quit", frame)
        if cv2.waitKey(1) & 0xFF == ord("q"):
            break

    cap.release()
    cv2.destroyAllWindows()

    print("\n── Record these in your test document ──")
    print(f"  Resolution  : {w} × {h}")
    print(f"  Actual FPS  : {actual_fps:.1f}")
    if actual_fps > 0:
        print(f"  TTFA        : {100/actual_fps:.1f} seconds")


if __name__ == "__main__":
    idx = 0
    if "--index" in sys.argv:
        try:
            idx = int(sys.argv[sys.argv.index("--index") + 1])
        except (IndexError, ValueError):
            pass
    check(idx)
