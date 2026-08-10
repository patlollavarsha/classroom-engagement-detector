"""
app.py
------
Flask backend for the Classroom Engagement Detector.

Run with:  python app.py
Then open: http://127.0.0.1:5000
"""

import cv2
import time
import threading
from datetime import datetime
from flask import Flask, render_template, Response, jsonify, request

import database as db
from detection import EngagementDetector

app = Flask(__name__)

# ---- Global state (simple, single-webcam, single-session app) ----
detector = EngagementDetector()
camera = None
camera_lock = threading.Lock()

state = {
    "session_id": None,
    "class_name": None,
    "is_running": False,
    "latest": {"num_faces": 0, "num_engaged": 0, "engagement_pct": 0.0},
    "log_interval_sec": 3,   # how often we write an aggregate row to the DB
    "last_log_time": 0,
}


def get_camera():
    global camera
    with camera_lock:
        if camera is None:
            camera = cv2.VideoCapture(0)
    return camera


def gen_frames():
    """Generator that yields annotated JPEG frames for the MJPEG stream."""
    cam = get_camera()
    while True:
        success, frame = cam.read()
        if not success:
            time.sleep(0.1)
            continue

        result = detector.process_frame(frame)
        state["latest"] = {
            "num_faces": result["num_faces"],
            "num_engaged": result["num_engaged"],
            "engagement_pct": result["engagement_pct"],
        }

        # Log an aggregate row every N seconds while a session is running
        now = time.time()
        if state["is_running"] and state["session_id"] and \
                (now - state["last_log_time"]) >= state["log_interval_sec"]:
            db.log_engagement(
                state["session_id"], now,
                result["num_faces"], result["num_engaged"], result["engagement_pct"]
            )
            state["last_log_time"] = now

        ok, buffer = cv2.imencode(".jpg", result["annotated_frame"])
        if not ok:
            continue
        frame_bytes = buffer.tobytes()
        yield (b"--frame\r\n"
               b"Content-Type: image/jpeg\r\n\r\n" + frame_bytes + b"\r\n")


@app.route("/")
def home():
    return render_template("index.html")


@app.route("/monitor")
def monitor():
    return render_template("monitor.html", is_running=state["is_running"])


@app.route("/video_feed")
def video_feed():
    return Response(gen_frames(), mimetype="multipart/x-mixed-replace; boundary=frame")


@app.route("/api/status")
def api_status():
    return jsonify({
        "is_running": state["is_running"],
        "class_name": state["class_name"],
        "session_id": state["session_id"],
        **state["latest"],
    })


@app.route("/api/session/start", methods=["POST"])
def api_start_session():
    class_name = request.json.get("class_name", "Untitled Class")
    start_time = datetime.now().isoformat(timespec="seconds")
    session_id = db.start_session(class_name, start_time)

    state["session_id"] = session_id
    state["class_name"] = class_name
    state["is_running"] = True
    state["last_log_time"] = 0

    return jsonify({"session_id": session_id, "status": "started"})


@app.route("/api/session/stop", methods=["POST"])
def api_stop_session():
    if not state["is_running"] or not state["session_id"]:
        return jsonify({"status": "no_active_session"}), 400

    end_time = datetime.now().isoformat(timespec="seconds")
    avg_pct = db.end_session(state["session_id"], end_time)

    finished_id = state["session_id"]
    state["is_running"] = False
    state["session_id"] = None
    state["class_name"] = None

    return jsonify({"status": "stopped", "session_id": finished_id, "avg_engagement": avg_pct})


@app.route("/history")
def history():
    sessions = db.get_all_sessions()
    return render_template("history.html", sessions=sessions)


@app.route("/session/<int:session_id>")
def session_detail(session_id):
    session_info = db.get_session(session_id)
    logs = db.get_session_logs(session_id)
    return render_template("session_detail.html", session=session_info, logs=logs)


@app.route("/api/session/<int:session_id>/logs")
def api_session_logs(session_id):
    logs = db.get_session_logs(session_id)
    return jsonify(logs)


@app.route("/settings", methods=["GET", "POST"])
def settings():
    if request.method == "POST":
        try:
            new_threshold = float(request.form.get("yaw_threshold", 30))
            detector.yaw_threshold = new_threshold
        except ValueError:
            pass
    return render_template("settings.html", yaw_threshold=detector.yaw_threshold)


@app.route("/about")
def about():
    return render_template("about.html")


if __name__ == "__main__":
    db.init_db()
    app.run(debug=True, threaded=True)
