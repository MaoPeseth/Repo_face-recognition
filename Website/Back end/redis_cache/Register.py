import cv2
import numpy as np
from collections import defaultdict
from face_model import load_model
from redis_db import save_embedding, create_hnsw_index

# ================= SETTINGS =================
CAMERA_INDEX = 0
FLIP_CAMERA = True
SAMPLES_PER_INSTRUCTION = 5 

INSTRUCTIONS = [
    "Look straight at the camera",
    "Turn face LEFT", "Turn face RIGHT",
    "Look UP", "Look DOWN",
    "Wear glasses & Look straight",
    "wear glasses & Turn face LEFT",
    "Wear glasses & Turn face right",
    "Wear glasses & turn face up",
    "Wear glasses & turn face up",
    "Wear mask & Look straight",
    "Wear mask & Turn face LEFT",
    "Wear mask & Turn face right",
    "Wear mask & Turn face up",
    "Wear mask & Turn face down"
]
# ===========================================

app = load_model()
create_hnsw_index()

# Get User Input
person_id = input("Enter Student ID: ").strip()
name = input("Enter Student Name: ").strip()

cap = cv2.VideoCapture(CAMERA_INDEX, cv2.CAP_DSHOW)
instruction_embeddings = defaultdict(list)

def wait_for_key(instruction):
    while True:
        ret, frame = cap.read()
        if not ret: continue
        if FLIP_CAMERA: frame = cv2.flip(frame, 1)

        cv2.putText(frame, f"Goal: {instruction}", (30, 40), cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 255, 0), 2)
        cv2.putText(frame, "Press 's' to start | 'n' to skip | ESC to exit", (30, 80), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 255), 1)
        cv2.imshow("Enrollment", frame)
        
        key = cv2.waitKey(1) & 0xFF
        if key == ord('s'): return "start"
        if key == ord('n'): return "skip"
        if key == 27: return "exit"

def collect_embeddings(instruction):
    collected = 0
    while collected < SAMPLES_PER_INSTRUCTION:
        ret, frame = cap.read()
        if not ret: continue
        if FLIP_CAMERA: frame = cv2.flip(frame, 1)

        faces = app.get(frame)
        if len(faces) == 1:
            face = faces[0]
            emb = face.normed_embedding.astype(np.float32)
            instruction_embeddings[instruction].append(emb)
            collected += 1
            
            box = face.bbox.astype(int)
            cv2.rectangle(frame, (box[0], box[1]), (box[2], box[3]), (0, 255, 0), 2)

        cv2.putText(frame, f"Capturing: {collected}/{SAMPLES_PER_INSTRUCTION}", (30, 40), cv2.FONT_HERSHEY_SIMPLEX, 0.8, (255, 255, 0), 2)
        cv2.imshow("Enrollment", frame)
        if cv2.waitKey(1) & 0xFF == 27: return False
    return True

# --- MAIN LOOP ---
for instr in INSTRUCTIONS:
    action = wait_for_key(instr)
    if action == "start":
        if not collect_embeddings(instr): break
    elif action == "skip": continue
    elif action == "exit": break

cap.release()
cv2.destroyAllWindows()

# --- SAVE TO REDIS WITH UNIQUE ID CHECK ---
all_embs = [emb for sublist in instruction_embeddings.values() for emb in sublist]

if len(all_embs) > 0:
    # Blend all angles into ONE master vector
    avg_emb = np.mean(all_embs, axis=0)
    avg_emb /= np.linalg.norm(avg_emb)
    avg_emb = avg_emb.astype(np.float32)

    # Attempt to save
    success = save_embedding(person_id, name, avg_emb)

    if success:
        print(f"\n[SUCCESS] Registered {name} (ID: {person_id}) with {len(all_embs)} samples.")
    else:
        print(f"\n[ERROR] THE ID '{person_id}' ALREADY EXISTS!")
        print("Registration failed to prevent duplicate data.")
else:
    print("\n[CANCELLED] No data collected.")