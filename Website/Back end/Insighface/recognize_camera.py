import cv2
import threading
import time
import numpy as np
import redis
from ultralytics import YOLO
from face_model import load_model

# ================= SETTINGS =================
STREAM_URL       = "rtsp://10.4.70.240:8554/cam"# change to your IP
YOLO_MODEL_PATH  = r"D:\Face_recogniton\runses\runs\detect\Detect object for image and screen\weights\best.pt"
CONF_THRESHOLD   = 0.3
FACE_THRESHOLD   = 0.5
FPS_SMOOTHING    = 0.9
RECONNECT_DELAY  = 3
# ===========================================


# ─── STREAM READER (background thread) ───
class StreamReader:
    def __init__(self, url):
        self.url = url
        self.frame = None
        self.running = True
        self.connected = False
        self.thread = threading.Thread(target=self.update, daemon=True)
        self.thread.start()

    def update(self):
        while self.running:
            cap = cv2.VideoCapture(self.url)
            cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)

            if not cap.isOpened():
                print(f"[WARN] Cannot connect — retrying in {RECONNECT_DELAY}s...")
                self.connected = False
                time.sleep(RECONNECT_DELAY)
                continue

            print("[INFO] Stream connected!")
            self.connected = True

            while self.running:
                ret, frame = cap.read()
                if not ret:
                    print("[WARN] Stream lost — reconnecting...")
                    self.connected = False
                    break
                self.frame = frame

            cap.release()
            time.sleep(RECONNECT_DELAY)

    def read(self):
        return self.frame

    def stop(self):
        self.running = False


# ─── INIT MODELS ───
print("[INFO] Loading YOLO model...")
yolo_model = YOLO(YOLO_MODEL_PATH)
class_names = yolo_model.names

print("[INFO] Loading Face Recognition model...")
r = redis.Redis(host="localhost", port=6379, decode_responses=False)
face_app = load_model()

# ─── START STREAM ───
print("[INFO] Connecting to stream...")
stream = StreamReader(STREAM_URL)

print("[INFO] Waiting for first frame...")
while stream.frame is None:
    time.sleep(0.1)

print("[INFO] All systems ready! Press ESC to quit.")

fps = 0.0
alert_message = ""
alert_timer = 0


# ─── HELPER — Draw filled label ───
def draw_label(frame, text, x, y, bg_color, text_color=(255, 255, 255)):
    (lw, lh), _ = cv2.getTextSize(text, cv2.FONT_HERSHEY_SIMPLEX, 0.7, 2)
    cv2.rectangle(frame, (x, y - lh - 12), (x + lw + 8, y), bg_color, -1)
    cv2.putText(frame, text, (x + 4, y - 6),
                cv2.FONT_HERSHEY_SIMPLEX, 0.7, text_color, 2)


# ─── HELPER — Draw top banner ───
def draw_banner(frame, text, color):
    overlay = frame.copy()
    cv2.rectangle(overlay, (0, 0), (frame.shape[1], 55), color, -1)
    cv2.addWeighted(overlay, 0.6, frame, 0.4, 0, frame)
    text_size = cv2.getTextSize(text, cv2.FONT_HERSHEY_SIMPLEX, 1.0, 2)[0]
    x = (frame.shape[1] - text_size[0]) // 2
    cv2.putText(frame, text, (x, 38),
                cv2.FONT_HERSHEY_SIMPLEX, 1.0, (255, 255, 255), 2)


while True:
    start_time = time.time()

    frame = stream.read()

    # ─── WAITING SCREEN ───
    if frame is None or not stream.connected:
        blank = np.zeros((480, 640, 3), dtype=np.uint8)
        cv2.putText(blank, "Reconnecting to stream...",
                    (80, 240), cv2.FONT_HERSHEY_SIMPLEX,
                    0.8, (0, 255, 255), 2)
        cv2.imshow("Security System", blank)
        if cv2.waitKey(1) & 0xFF == 27:
            break
        continue

    frame = frame.copy()
    frame = cv2.flip(frame, 1)

    cheating_detected = False
    face_results = []

    # ══════════════════════════════════════
    #   1. YOLO — Cheat / Spoof Detection
    # ══════════════════════════════════════
    yolo_results = yolo_model(frame, conf=CONF_THRESHOLD, verbose=False)

    for r_yolo in yolo_results:
        for box in r_yolo.boxes:
            x1, y1, x2, y2 = map(int, box.xyxy[0])
            cls_id = int(box.cls[0])
            conf = float(box.conf[0])

            # Boundary safety
            x1, y1 = max(0, x1), max(0, y1)
            x2, y2 = min(frame.shape[1], x2), min(frame.shape[0], y2)

            roi = frame[y1:y2, x1:x2]
            if roi.size == 0:
                continue

            # Blur detected region
            k_size = int(roi.shape[1] / 3)
            if k_size % 2 == 0: k_size += 1
            if k_size < 3: k_size = 3
            frame[y1:y2, x1:x2] = cv2.medianBlur(roi, k_size)

            # Red box + label
            cheating_detected = True
            cv2.rectangle(frame, (x1, y1), (x2, y2), (0, 0, 255), 3)
            draw_label(frame, "You Are Cheating!", x1, y1, (0, 0, 200))

            # Confidence
            cv2.putText(frame, f"Conf: {conf:.2f}",
                        (x1, y2 + 20),
                        cv2.FONT_HERSHEY_SIMPLEX,
                        0.5, (0, 0, 255), 1)

    # ══════════════════════════════════════
    #   2. FACE RECOGNITION
    # ══════════════════════════════════════
    faces = face_app.get(frame)

    for face in faces:
        emb = face.normed_embedding.astype(np.float32)
        box = face.bbox.astype(int)
        x1, y1, x2, y2 = box[0], box[1], box[2], box[3]

        label = "Unknown"
        color = (0, 0, 255)    # red = unknown
        bg_color = (0, 0, 180)

        try:
            res = r.execute_command(
                "FT.SEARCH", "idx:faces",
                "*=>[KNN 1 @embedding $vec AS dist]",
                "PARAMS", "2", "vec", emb.tobytes(),
                "SORTBY", "dist",
                "RETURN", "2", "name", "dist",
                "DIALECT", "2"
            )

            if res[0] > 0:
                fields = res[2]
                result = dict(zip(fields[::2], fields[1::2]))
                name = result[b"name"].decode()
                dist = float(result[b"dist"])

                if dist < FACE_THRESHOLD:
                    label = f"{name} ({1 - dist:.2f})"
                    color = (0, 255, 0)      # green = recognized
                    bg_color = (0, 180, 0)

        except Exception as e:
            print(f"[ERROR] Redis: {e}")

        # Draw face box
        cv2.rectangle(frame, (x1, y1), (x2, y2), color, 2)
        draw_label(frame, label, x1, y1, bg_color)

        # If cheating AND recognized — extra warning
        if cheating_detected and label != "Unknown":
            cv2.putText(frame,
                        f"!! {label.split(' ')[0]} is cheating !!",
                        (x1, y2 + 40),
                        cv2.FONT_HERSHEY_SIMPLEX,
                        0.7, (0, 0, 255), 2)

    # ══════════════════════════════════════
    #   3. BANNERS & OVERLAYS
    # ══════════════════════════════════════

    # Top banner
    if cheating_detected:
        draw_banner(frame, "⚠  CHEATING DETECTED  ⚠", (0, 0, 180))
    elif len(faces) > 0:
        draw_banner(frame, "✓  Face Recognition Active", (0, 120, 0))
    else:
        draw_banner(frame, "Scanning...", (40, 40, 40))

    # ─── FPS ───
    end_time = time.time()
    curr_fps = 1.0 / (end_time - start_time + 0.0001)
    fps = FPS_SMOOTHING * fps + (1 - FPS_SMOOTHING) * curr_fps

    # ─── Bottom status bar ───
    bar_y = frame.shape[0] - 40
    overlay2 = frame.copy()
    cv2.rectangle(overlay2, (0, bar_y), (frame.shape[1], frame.shape[0]),
                  (30, 30, 30), -1)
    cv2.addWeighted(overlay2, 0.7, frame, 0.3, 0, frame)

    status_color = (0, 255, 0) if stream.connected else (0, 0, 255)
    status_text = "LIVE" if stream.connected else "DISCONNECTED"

    cv2.putText(frame, f"FPS: {fps:.1f}",
                (10, frame.shape[0] - 12),
                cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 0), 1)

    cv2.putText(frame, f"Status: {status_text}",
                (120, frame.shape[0] - 12),
                cv2.FONT_HERSHEY_SIMPLEX, 0.6, status_color, 1)

    cv2.putText(frame, f"Faces: {len(faces)}",
                (300, frame.shape[0] - 12),
                cv2.FONT_HERSHEY_SIMPLEX, 0.6, (200, 200, 200), 1)

    cv2.putText(frame, f"Cheating: {'YES' if cheating_detected else 'NO'}",
                (400, frame.shape[0] - 12),
                cv2.FONT_HERSHEY_SIMPLEX, 0.6,
                (0, 0, 255) if cheating_detected else (0, 255, 0), 1)

    cv2.imshow("Security System — Live Stream", frame)

    if cv2.waitKey(1) & 0xFF == 27:
        break

# ─── CLEANUP ───
stream.stop()
cv2.destroyAllWindows()
print("[INFO] System stopped.")