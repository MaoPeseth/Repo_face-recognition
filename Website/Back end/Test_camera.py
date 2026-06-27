import cv2
import threading

STREAM_URL = "rtsp://10.4.70.240:8554/cam"  # change to your IP

class StreamReader:
    def __init__(self, url):
        self.cap = cv2.VideoCapture(url)
        self.cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)
        self.frame = None
        self.running = True
        # Read frames in background thread
        self.thread = threading.Thread(target=self.update, daemon=True)
        self.thread.start()

    def update(self):
        while self.running:
            ret, frame = self.cap.read()
            if ret:
                self.frame = frame  # always keep latest frame

    def read(self):
        return self.frame

    def stop(self):
        self.running = False
        self.cap.release()


print("[INFO] Connecting to stream...")
stream = StreamReader(STREAM_URL)

print("[INFO] Stream started! Press ESC to quit")

while True:
    frame = stream.read()

    if frame is None:
        continue

    cv2.imshow("Live Stream", frame)

    if cv2.waitKey(1) & 0xFF == 27:
        break

stream.stop()
cv2.destroyAllWindows()