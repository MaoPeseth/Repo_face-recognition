"""
debug_yolo.py
Hold a printed photo or screen in front of the camera.
Shows EXACTLY what YOLO detects (raw, before any filters).
Press Q to quit.
"""
import cv2
from ultralytics import YOLO

MODEL_PATH = r"D:\Face_recogniton\website\Detect_object_for_printed_image_and_screen\weights\best.pt"
model = YOLO(MODEL_PATH)
print(f"Classes: {model.names}")

cap = cv2.VideoCapture(0)
cap.set(cv2.CAP_PROP_FRAME_WIDTH,  1280)
cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 720)

CONF = 0.10   # very low — shows everything YOLO even slightly sees
IOU  = 0.70
IMGSZ = 416

print("Hold printed photo or screen in front of camera. Press Ctrl+C to stop.\n")

frame_n = 0
while True:
    ret, frame = cap.read()
    if not ret:
        print("[ERROR] Lost camera feed")
        break

    frame_n += 1
    if frame_n % 3 != 0:
        continue

    results = model.predict(frame, conf=CONF, iou=IOU, imgsz=IMGSZ, verbose=False)

    dets = []
    for r in results:
        for box in r.boxes:
            cls_name = model.names[int(box.cls[0])]
            conf_val = float(box.conf[0])
            x1, y1, x2, y2 = map(int, box.xyxy[0])
            fh, fw = frame.shape[:2]
            area_pct = ((x2-x1)*(y2-y1)) / (fw*fh) * 100
            dets.append((cls_name, conf_val, area_pct, (x1,y1,x2,y2)))

    if dets:
        print(f"Frame {frame_n}:")
        for cls_name, conf_val, area_pct, bbox in dets:
            status = "BLOCKED" if conf_val >= 0.40 and area_pct < 40 else "filtered-out"
            print(f"  [{cls_name}]  conf={conf_val:.2f}  area={area_pct:.1f}%  → {status}")
    else:
        if frame_n % 90 == 0:
            print(f"Frame {frame_n} — nothing detected")

cap.release()
