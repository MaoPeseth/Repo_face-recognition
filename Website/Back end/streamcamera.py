from flask import Flask, Response
import cv2

app = Flask(__name__)

# Open USB camera (0 = default webcam)
camera = cv2.VideoCapture(0)

# Set resolution (optional but recommended)
camera.set(3, 640)  # width
camera.set(4, 480)  # height

def generate_frames():
    while True:
        success, frame = camera.read()
        if not success:
            break
        else:
            # Encode frame as JPEG
            ret, buffer = cv2.imencode('.jpg', frame)
            frame = buffer.tobytes()

            # Stream frame
            yield (b'--frame\r\n'
                   b'Content-Type: image/jpeg\r\n\r\n' + frame + b'\r\n')

@app.route('/')
def home():
    return """
    <h2>USB Camera Stream</h2>
    <img src="/video" width="640" height="480">
    """

@app.route('/video')
def video():
    return Response(generate_frames(),
                    mimetype='multipart/x-mixed-replace; boundary=frame')

if __name__ == "__main__":
    # IMPORTANT: host='0.0.0.0' يسمح لأي جهاز يشوفه
    app.run(host='0.0.0.0', port=5000, debug=True)