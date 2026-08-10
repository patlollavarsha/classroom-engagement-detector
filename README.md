# Classroom Engagement Detector

A privacy-first computer vision project that estimates classroom engagement
in real time — without identifying any individual student.

It uses your webcam to detect faces, estimates whether each face is
oriented toward the camera ("Focused") or turned away ("Distracted"),
and logs an **aggregate** engagement percentage over time. No face is
ever matched to a name or stored as an identity — only anonymous counts
are saved.

---

## 1. Requirements

- Python 3.9–3.12
- A webcam
- Internet connection (only for the **first run**, to download the ~4MB
  face-landmark model)

## 2. Setup

```bash
# 1. Create and activate a virtual environment (recommended)
python -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate

# 2. Install dependencies
pip install -r requirements.txt

# 3. Run the app
python app.py
```

Then open **http://127.0.0.1:5000** in your browser.

> On the very first run, the app automatically downloads
> `face_landmarker.task` (MediaPipe's face landmark model) into the
> project folder. This requires internet access once; after that it
> works fully offline.

## 3. How to Use

1. Go to **Live Monitor**.
2. Type a class name (e.g. "CS101 - Period 3") and click **Start Session**.
3. Point your webcam at yourself/a group — you'll see live bounding boxes
   labeled "Focused" (green) or "Distracted" (red), plus a running
   engagement percentage.
4. Click **Stop Session** when done.
5. Go to **History** to see all past sessions, and click into any session
   to see an engagement-over-time graph.

## 4. Project Structure

```
classroom-engagement-detector/
├── app.py              # Flask backend, routes, webcam streaming
├── detection.py        # Core CV logic (MediaPipe FaceLandmarker + head-pose)
├── database.py         # SQLite storage (aggregate data only, no identities)
├── requirements.txt
├── templates/           # HTML pages (Jinja2)
│   ├── base.html
│   ├── index.html       # Home page
│   ├── monitor.html     # Live monitor with webcam feed
│   ├── history.html     # List of past sessions
│   ├── session_detail.html  # Engagement graph for one session
│   ├── settings.html    # Sensitivity calibration
│   └── about.html       # Methodology + privacy explanation
└── static/
    ├── css/style.css
    └── js/monitor.js
```

## 5. How the Detection Works (for your report/viva)

1. **Face detection & landmarks** — Each webcam frame is passed to
   MediaPipe's `FaceLandmarker`, which returns 3D facial landmarks for
   every detected face, entirely on-device (no cloud calls).
2. **Head pose estimation** — The model also returns a 4×4
   transformation matrix per face. The rotation part of this matrix is
   decomposed to get the head's **yaw angle** (how far left/right it's
   turned relative to the camera).
3. **Classification** — If yaw is within a threshold (default ±30°,
   adjustable in Settings), the face is labeled "Focused"; otherwise
   "Distracted."
4. **Aggregation** — Every few seconds, the app writes one row to the
   database: `(timestamp, num_faces, num_engaged, engagement_pct)`.
   No image or identity is ever saved.
5. **Reporting** — The History and Session Detail pages read this
   aggregate data back and chart it with Chart.js.

## 6. Known Limitations (mention these — it shows depth of understanding)

- Head orientation is a **proxy** for attention, not a direct measure —
  a student could be turned away for a legitimate reason (group work,
  writing notes).
- Accuracy drops in poor lighting, at extreme camera angles, or when
  faces are partially occluded (masks, hair, hands).
- This is a **classroom-level** trend tool, not an individual
  performance-tracking system — by design, it cannot single out a
  specific student.

## 7. Possible Extensions (if you want to go further)

- Add phone-in-hand detection using a small object-detection model
  alongside face detection.
- Export session reports as PDF/CSV for teachers.
- Add a simple login system for teachers to manage their own classes.
- Fine-tune the yaw threshold automatically based on typical classroom
  camera placement.
