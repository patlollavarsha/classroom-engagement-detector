"""
detection.py
-------------
Core engagement-detection engine, built on MediaPipe's FaceLandmarker
(Tasks API - the current MediaPipe API as of mediapipe 0.10.x).

PRIVACY-FIRST DESIGN:
This module NEVER identifies who a person is. It only detects HOW MANY
faces are visible and WHICH DIRECTION each face is oriented (forward /
turned away). No face is matched to a name, ID, or stored embedding.
Only aggregate, anonymous counts are produced.

How orientation is estimated:
FaceLandmarker can output a 4x4 "facial transformation matrix" per
detected face when output_facial_transformation_matrixes=True. The
rotation part of that matrix directly gives us the head's yaw/pitch/roll
relative to the camera - no manual solvePnP needed. If a head's yaw is
beyond a threshold, we count it as "not facing forward" (a proxy for
disengagement).
"""

import os
import time
import math
import urllib.request

import cv2
import numpy as np
import mediapipe as mp
from mediapipe.tasks import python as mp_python
from mediapipe.tasks.python import vision

MODEL_FILENAME = "face_landmarker.task"
MODEL_PATH = os.path.join(os.path.dirname(__file__), MODEL_FILENAME)
MODEL_URL = (
    "https://storage.googleapis.com/mediapipe-models/face_landmarker/"
    "face_landmarker/float16/1/face_landmarker.task"
)

YAW_THRESHOLD_DEG = 30.0


def ensure_model_downloaded():
    """Download the FaceLandmarker model file on first run, if not present."""
    if os.path.exists(MODEL_PATH):
        return
    print(f"[setup] Downloading face landmark model to {MODEL_PATH} ...")
    urllib.request.urlretrieve(MODEL_URL, MODEL_PATH)
    print("[setup] Model downloaded.")


def _yaw_from_matrix(matrix_4x4):
    """Extract yaw angle (degrees) from a 4x4 facial transformation matrix."""
    r = matrix_4x4[:3, :3]
    sy = math.sqrt(r[0, 0] ** 2 + r[1, 0] ** 2)
    yaw = math.degrees(math.atan2(-r[2, 0], sy))
    return yaw


class EngagementDetector:
    def __init__(self, max_faces=30, yaw_threshold=YAW_THRESHOLD_DEG):
        ensure_model_downloaded()

        base_options = mp_python.BaseOptions(model_asset_path=MODEL_PATH)
        options = vision.FaceLandmarkerOptions(
            base_options=base_options,
            running_mode=vision.RunningMode.VIDEO,
            num_faces=max_faces,
            output_face_blendshapes=False,
            output_facial_transformation_matrixes=True,
            min_face_detection_confidence=0.5,
            min_tracking_confidence=0.5,
        )
        self.landmarker = vision.FaceLandmarker.create_from_options(options)
        self.yaw_threshold = yaw_threshold
        self._start_time = time.time()

    def _timestamp_ms(self):
        return int((time.time() - self._start_time) * 1000)

    def process_frame(self, frame):
        """
        Analyze a single BGR frame (as read by OpenCV).
        Returns a dict: {
            'num_faces': int,
            'num_engaged': int,
            'engagement_pct': float,
            'annotated_frame': np.ndarray,
            'timestamp': float
        }
        No identity information is ever stored or returned.
        """
        rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        mp_image = mp.Image(image_format=mp.ImageFormat.SRGB, data=rgb)

        result = self.landmarker.detect_for_video(mp_image, self._timestamp_ms())

        annotated = frame.copy()
        h, w = frame.shape[:2]
        num_faces = 0
        num_engaged = 0

        face_landmarks_list = result.face_landmarks or []
        transform_list = result.facial_transformation_matrixes or []

        for i, landmarks in enumerate(face_landmarks_list):
            num_faces += 1

            yaw = None
            if i < len(transform_list):
                yaw = _yaw_from_matrix(np.array(transform_list[i]))

            engaged = yaw is not None and abs(yaw) <= self.yaw_threshold
            if engaged:
                num_engaged += 1

            xs = [lm.x * w for lm in landmarks]
            ys = [lm.y * h for lm in landmarks]
            x1, x2 = int(min(xs)), int(max(xs))
            y1, y2 = int(min(ys)), int(max(ys))

            color = (0, 200, 0) if engaged else (0, 0, 220)
            label = "Focused" if engaged else "Distracted"
            cv2.rectangle(annotated, (x1, y1), (x2, y2), color, 2)
            cv2.putText(annotated, label, (x1, y1 - 8),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.55, color, 2)

        engagement_pct = (num_engaged / num_faces * 100.0) if num_faces > 0 else 0.0

        return {
            "num_faces": num_faces,
            "num_engaged": num_engaged,
            "engagement_pct": round(engagement_pct, 1),
            "annotated_frame": annotated,
            "timestamp": time.time(),
        }

    def close(self):
        self.landmarker.close()
