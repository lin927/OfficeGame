"""从门口摄像头或示例片段读画面，识别姿势并叠上搭档。"""

import os
import socket
import subprocess
import threading
import time
from urllib.parse import urlparse

import cv2
import mediapipe as mp
import numpy as np
from mediapipe.tasks.python import vision
from mediapipe.tasks.python.core import base_options as base_options_lib

from app.draw import render_frame
from app.logic import BuddyGame

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MODEL_PATH = os.path.join(ROOT, "models", "pose_landmarker_lite.task")
SAMPLE_PATH = os.path.join(ROOT, "samples", "person-raising-hands.mp4")


def _tcp_open(host, port, timeout):
    sock = socket.socket()
    sock.settimeout(timeout)
    try:
        sock.connect((host, port))
        return True
    except OSError:
        return False
    finally:
        sock.close()


def probe_rtsp(url, timeout=4):
    """只判断流能不能打开。地址里的口令不会写进返回值。"""
    parsed = urlparse(url)
    host = parsed.hostname
    port = parsed.port or 554
    if not host:
        return False, "摄像头地址不完整"
    label = f"{host}:{port}"
    if not _tcp_open(host, port, timeout):
        return False, f"办公室摄像头 {label} 连不上（连接超时）"
    try:
        result = subprocess.run(
            [
                "ffprobe",
                "-v",
                "error",
                "-rtsp_transport",
                "tcp",
                "-i",
                url,
                "-show_entries",
                "stream=codec_name",
                "-of",
                "csv=p=0",
            ],
            timeout=timeout,
            capture_output=True,
        )
    except subprocess.TimeoutExpired:
        return False, f"办公室摄像头 {label} 没有在超时时间内返回画面"
    if result.returncode != 0:
        return False, f"办公室摄像头 {label} 拒绝了这路视频流"
    return True, label


def _open_capture(url):
    os.environ["OPENCV_FFMPEG_CAPTURE_OPTIONS"] = "rtsp_transport;tcp|stimeout;4000000"
    capture = cv2.VideoCapture(url, cv2.CAP_FFMPEG)
    capture.set(cv2.CAP_PROP_OPEN_TIMEOUT_MSEC, 4000)
    capture.set(cv2.CAP_PROP_READ_TIMEOUT_MSEC, 4000)
    return capture


def _landmarks_to_points(landmarks):
    points = {}
    for index, landmark in enumerate(landmarks):
        visibility = getattr(landmark, "visibility", 1.0) or 0.0
        points[index] = (landmark.x, landmark.y, visibility)
    return points


class Pipeline(threading.Thread):
    def __init__(self, rtsp_url=""):
        super().__init__(daemon=True)
        self.rtsp_url = rtsp_url.strip()
        self.game = BuddyGame()
        self.lock = threading.Lock()
        self.jpeg = None
        self.state = {
            "source": "starting",
            "camera_error": None,
            "camera_label": None,
            "line": "正在准备画面",
            "user_pose_name": "—",
            "character_name": "还没有",
            "character_pose": "—",
            "score": 0,
            "present": False,
        }
        self._halt = threading.Event()

    def stop(self):
        self._halt.set()

    def snapshot(self):
        with self.lock:
            return dict(self.state), self.jpeg

    def run(self):
        capture, source, error, label = self._open_source()
        with self.lock:
            self.state["source"] = source
            self.state["camera_error"] = error
            self.state["camera_label"] = label
        if capture is None:
            return

        landmarker = self._make_landmarker()
        timestamp_ms = 0
        from app.logic import classify_pose

        source_label = "示例人物 · 同一套识别" if source == "sample" else "门口摄像头"
        fps = capture.get(cv2.CAP_PROP_FPS) or 24
        if fps < 1 or fps > 60:
            fps = 24
        frame_interval = 1.0 / fps if source == "sample" else 0
        next_tick = time.perf_counter()
        try:
            while not self._halt.is_set():
                ok, frame = capture.read()
                if not ok or frame is None:
                    if source == "sample":
                        capture.set(cv2.CAP_PROP_POS_FRAMES, 0)
                        continue
                    capture.release()
                    time.sleep(0.4)
                    capture = _open_capture(self.rtsp_url)
                    continue

                display = _fit(frame, 960)
                rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
                timestamp_ms += 66
                image = mp.Image(image_format=mp.ImageFormat.SRGB, data=np.ascontiguousarray(rgb))
                result = landmarker.detect_for_video(image, timestamp_ms)
                points = {}
                pose = "idle"
                if result.pose_landmarks:
                    points = _landmarks_to_points(result.pose_landmarks[0])
                    pose = classify_pose(points)
                now = time.monotonic()
                game_state = self.game.update(pose, now)
                character = game_state.get("character")
                try:
                    rendered = render_frame(
                        display,
                        {"points": points, "now": now},
                        game_state,
                        source_label,
                    )
                except Exception as exc:
                    print(f"绘制失败: {exc}", flush=True)
                    rendered = display
                encoded = cv2.imencode(".jpg", cv2.cvtColor(np.array(rendered), cv2.COLOR_RGB2BGR), [int(cv2.IMWRITE_JPEG_QUALITY), 82])[1].tobytes()
                public = {
                    "source": source,
                    "camera_error": error,
                    "camera_label": label,
                    "line": game_state["line"],
                    "user_pose": game_state["user_pose"],
                    "user_pose_name": game_state["user_pose_name"],
                    "character_name": character["name"] if character else "还没有",
                    "character_pose": character["pose_name"] if character else "—",
                    "score": game_state["score"],
                    "present": game_state["present"],
                    "reacting": game_state["reacting"],
                }
                with self.lock:
                    self.jpeg = encoded
                    self.state = public
                if frame_interval:
                    next_tick += frame_interval
                    delay = next_tick - time.perf_counter()
                    if delay > 0:
                        time.sleep(delay)
                    elif delay < -0.5:
                        next_tick = time.perf_counter()
        finally:
            capture.release()
            landmarker.close()

    def _open_source(self):
        if self.rtsp_url:
            ok, detail = probe_rtsp(self.rtsp_url)
            if ok:
                capture = _open_capture(self.rtsp_url)
                if capture.isOpened():
                    return capture, "rtsp", None, detail
                capture.release()
                detail = f"{detail} 已连通，但读不到画面"
            if not os.path.exists(SAMPLE_PATH):
                return None, "offline", detail, None
            capture = cv2.VideoCapture(SAMPLE_PATH)
            if not capture.isOpened():
                return None, "offline", detail, None
            return capture, "sample", detail, None

        capture = cv2.VideoCapture(SAMPLE_PATH)
        if not capture.isOpened():
            return None, "offline", "没有找到示例画面", None
        return capture, "sample", "没有配置门口摄像头地址", None

    def _make_landmarker(self):
        options = vision.PoseLandmarkerOptions(
            base_options=base_options_lib.BaseOptions(model_asset_path=MODEL_PATH),
            running_mode=vision.RunningMode.VIDEO,
            num_poses=1,
            min_pose_detection_confidence=0.4,
            min_pose_presence_confidence=0.4,
            min_tracking_confidence=0.4,
        )
        return vision.PoseLandmarker.create_from_options(options)


def _fit(frame, width):
    height, source_width = frame.shape[:2]
    if source_width == width:
        return frame
    scale = width / source_width
    interpolation = cv2.INTER_AREA if scale < 1 else cv2.INTER_CUBIC
    return cv2.resize(frame, (width, int(round(height * scale))), interpolation=interpolation)
