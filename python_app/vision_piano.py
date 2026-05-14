from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Dict, List, Optional, Set, Tuple
import json
import time

import cv2
import mediapipe as mp
import numpy as np
import requests


WHITE_NOTE_PATTERN = {0, 2, 4, 5, 7, 9, 11}
BLACK_NOTE_PATTERN = {1, 3, 6, 8, 10}


@dataclass
class VirtualKey:
    note: int
    name: str
    rect: Tuple[int, int, int, int]
    is_black: bool


def midi_note_name(note: int) -> str:
    names = ["C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B"]
    return f"{names[note % 12]}{note // 12 - 1}"


class VisionPiano:
    def __init__(
        self,
        playback,
        camera_index: int = 0,
        snapshot_url: str = "http://192.168.1.100:8080/shot.jpg",
        frame_source: str = "snapshot",
        start_note: int = 60,
        white_key_count: int = 14,
        plane_width: int = 1400,
        plane_height: int = 420,
        calibration_path: str = "vision_piano_calibration.json",
        mirror: bool = True,
        request_timeout: float = 0.12,
    ) -> None:
        self.playback = playback
        self.camera_index = int(camera_index)
        self.snapshot_url = snapshot_url
        self.frame_source = frame_source
        self.request_timeout = float(request_timeout)

        self.start_note = int(start_note)
        self.white_key_count = int(white_key_count)
        self.plane_width = int(plane_width)
        self.plane_height = int(plane_height)
        self.calibration_path = Path(calibration_path)
        self.mirror = bool(mirror)

        self.running = False
        self.cap = None

        self.window_name = "Vision Piano - Camera Overlay"
        self.plane_window_name = "Vision Piano - Top View"

        self.calibration_points: List[Tuple[int, int]] = []
        self.homography: Optional[np.ndarray] = None
        self.inverse_homography: Optional[np.ndarray] = None
        self.calibrating = False

        self.active_notes: Set[int] = set()
        self.last_trigger_time: Dict[int, float] = {}
        self.note_cooldown_s = 0.025

        self.mp_hands = None
        self.hands = None
        self.mp_draw = None

        self.show_top_view = True
        self.draw_debug = True
        self.overlay_alpha = 0.72

    def configure_source(
        self,
        frame_source: str,
        camera_index: int = 0,
        snapshot_url: str = "",
        mirror: Optional[bool] = None,
        request_timeout: Optional[float] = None,
    ) -> None:
        was_running = self.running
        if was_running:
            self.stop()

        if frame_source not in ("camera", "snapshot"):
            raise ValueError("frame_source must be camera or snapshot")

        self.frame_source = frame_source
        self.camera_index = int(camera_index)
        if snapshot_url:
            self.snapshot_url = snapshot_url
        if mirror is not None:
            self.mirror = bool(mirror)
        if request_timeout is not None:
            self.request_timeout = float(request_timeout)

        if was_running:
            self.start()

    def start(self) -> None:
        if self.running:
            return

        if self.frame_source == "camera":
            self.cap = cv2.VideoCapture(self.camera_index)
            if not self.cap.isOpened():
                raise RuntimeError(f"Kamera açılamadı: index={self.camera_index}")
            try:
                self.cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)
            except Exception:
                pass
        else:
            self.cap = None
            test_frame = self._read_snapshot_frame()
            if test_frame is None:
                raise RuntimeError(f"IP Webcam snapshot alınamadı: {self.snapshot_url}")

        self.mp_hands = mp.solutions.hands
        self.mp_draw = mp.solutions.drawing_utils
        self.hands = self.mp_hands.Hands(
            static_image_mode=False,
            max_num_hands=2,
            model_complexity=1,
            min_detection_confidence=0.55,
            min_tracking_confidence=0.55,
        )

        cv2.namedWindow(self.window_name)
        cv2.setMouseCallback(self.window_name, self._mouse_callback)

        self.load_calibration(silent=True, apply_source=False)
        self.running = True

    def stop(self) -> None:
        self._release_all_notes()
        self.running = False

        if self.cap is not None:
            try:
                self.cap.release()
            except Exception:
                pass
        self.cap = None

        if self.hands is not None:
            try:
                self.hands.close()
            except Exception:
                pass
        self.hands = None

        try:
            cv2.destroyWindow(self.window_name)
            cv2.destroyWindow(self.plane_window_name)
        except Exception:
            pass

    def toggle(self) -> None:
        if self.running:
            self.stop()
        else:
            self.start()

    def _read_frame(self):
        if self.frame_source == "snapshot":
            return self._read_snapshot_frame()

        if self.cap is None:
            return None

        try:
            for _ in range(2):
                self.cap.grab()
        except Exception:
            pass

        ok, frame = self.cap.read()
        if not ok:
            return None
        return frame

    def _read_snapshot_frame(self):
        try:
            r = requests.get(self.snapshot_url, timeout=self.request_timeout)
            if r.status_code != 200:
                return None
            img = np.frombuffer(r.content, dtype=np.uint8)
            return cv2.imdecode(img, cv2.IMREAD_COLOR)
        except Exception:
            return None

    def _mouse_callback(self, event, x, y, flags, param) -> None:
        if event != cv2.EVENT_LBUTTONDOWN:
            return
        if not self.calibrating:
            return
        if len(self.calibration_points) < 4:
            self.calibration_points.append((int(x), int(y)))
        if len(self.calibration_points) == 4:
            self._compute_homography()
            self.calibrating = False

    def clear_calibration(self) -> None:
        self.calibration_points = []
        self.homography = None
        self.inverse_homography = None
        self.calibrating = True

    def save_calibration(self) -> None:
        if len(self.calibration_points) != 4 or self.homography is None:
            return
        data = {
            "points": self.calibration_points,
            "plane_width": self.plane_width,
            "plane_height": self.plane_height,
            "start_note": self.start_note,
            "white_key_count": self.white_key_count,
            "mirror": self.mirror,
            "snapshot_url": self.snapshot_url,
            "frame_source": self.frame_source,
            "camera_index": self.camera_index,
            "request_timeout": self.request_timeout,
        }
        self.calibration_path.write_text(json.dumps(data, indent=2), encoding="utf-8")

    def load_calibration(self, silent: bool = False, apply_source: bool = True) -> None:
        if not self.calibration_path.exists():
            return
        try:
            data = json.loads(self.calibration_path.read_text(encoding="utf-8"))
            self.calibration_points = [tuple(map(int, p)) for p in data.get("points", [])]
            self.plane_width = int(data.get("plane_width", self.plane_width))
            self.plane_height = int(data.get("plane_height", self.plane_height))
            self.start_note = int(data.get("start_note", self.start_note))
            self.white_key_count = int(data.get("white_key_count", self.white_key_count))
            self.mirror = bool(data.get("mirror", self.mirror))
            if apply_source:
                self.snapshot_url = data.get("snapshot_url", self.snapshot_url)
                self.frame_source = data.get("frame_source", self.frame_source)
                self.camera_index = int(data.get("camera_index", self.camera_index))
                self.request_timeout = float(data.get("request_timeout", self.request_timeout))
            if len(self.calibration_points) == 4:
                self._compute_homography()
        except Exception:
            if not silent:
                raise

    def _compute_homography(self) -> None:
        src = np.array(self.calibration_points, dtype=np.float32)
        dst = np.array(
            [
                [0, self.plane_height - 1],
                [self.plane_width - 1, self.plane_height - 1],
                [self.plane_width - 1, 0],
                [0, 0],
            ],
            dtype=np.float32,
        )
        self.homography = cv2.getPerspectiveTransform(src, dst)
        self.inverse_homography = cv2.getPerspectiveTransform(dst, src)

    def update(self) -> None:
        if not self.running:
            return

        frame = self._read_frame()
        if frame is None:
            return

        if self.mirror:
            frame = cv2.flip(frame, 1)

        fingers = self._detect_fingertips(frame)
        keys = self._build_keys()
        touched_notes: Set[int] = set()

        if self.homography is not None:
            for fid, cam_xy in fingers.items():
                plane_xy = self._camera_to_plane(cam_xy)
                if plane_xy is None:
                    continue
                px, py = plane_xy
                note = self._hit_test(px, py, keys)
                if note is not None:
                    touched_notes.add(note)

        self._update_notes(touched_notes, time.time())

        plane = self._make_plane_keyboard(keys)

        if self.homography is not None:
            for fid, cam_xy in fingers.items():
                plane_xy = self._camera_to_plane(cam_xy)
                if plane_xy is None:
                    continue
                px, py = plane_xy
                cv2.circle(plane, (px, py), 12, (0, 255, 0), -1)
                cv2.putText(plane, fid, (px + 10, py - 10), cv2.FONT_HERSHEY_SIMPLEX, 0.45, (0, 255, 0), 1)

        self._draw_keyboard_overlay_on_camera(frame, plane)
        self._draw_camera_debug(frame, fingers)
        self._handle_keys()

        cv2.imshow(self.window_name, frame)
        if self.show_top_view:
            cv2.imshow(self.plane_window_name, plane)
        cv2.waitKey(1)

    def _detect_fingertips(self, frame) -> Dict[str, Tuple[int, int]]:
        h, w = frame.shape[:2]
        rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        result = self.hands.process(rgb)
        fingertips: Dict[str, Tuple[int, int]] = {}

        if not result.multi_hand_landmarks:
            return fingertips

        for hand_idx, hand_landmarks in enumerate(result.multi_hand_landmarks):
            for name, lm_id in {"index": 8, "middle": 12, "ring": 16, "pinky": 20}.items():
                lm = hand_landmarks.landmark[lm_id]
                fingertips[f"h{hand_idx}_{name}"] = (int(lm.x * w), int(lm.y * h))

            if self.mp_draw is not None and self.draw_debug:
                self.mp_draw.draw_landmarks(frame, hand_landmarks, self.mp_hands.HAND_CONNECTIONS)
        return fingertips

    def _camera_to_plane(self, xy: Tuple[int, int]) -> Optional[Tuple[int, int]]:
        if self.homography is None:
            return None
        pt = np.array([[[float(xy[0]), float(xy[1])]]], dtype=np.float32)
        warped = cv2.perspectiveTransform(pt, self.homography)[0][0]
        x, y = int(warped[0]), int(warped[1])
        if 0 <= x < self.plane_width and 0 <= y < self.plane_height:
            return x, y
        return None

    def _build_keys(self) -> List[VirtualKey]:
        white_w = self.plane_width / self.white_key_count
        white_notes = []
        note = self.start_note
        while len(white_notes) < self.white_key_count:
            if note % 12 in WHITE_NOTE_PATTERN:
                white_notes.append(note)
            note += 1

        keys: List[VirtualKey] = []
        for i, note in enumerate(white_notes):
            x1, x2 = int(i * white_w), int((i + 1) * white_w)
            keys.append(VirtualKey(note, midi_note_name(note), (x1, 0, x2, self.plane_height), False))

        black_h = int(self.plane_height * 0.62)
        black_w = int(white_w * 0.62)
        for i in range(len(white_notes) - 1):
            candidate = white_notes[i] + 1
            if candidate % 12 in BLACK_NOTE_PATTERN:
                center = int((i + 1) * white_w)
                keys.append(VirtualKey(candidate, midi_note_name(candidate), (center - black_w // 2, 0, center + black_w // 2, black_h), True))

        return sorted(keys, key=lambda k: 0 if k.is_black else 1)

    def _hit_test(self, x: int, y: int, keys: List[VirtualKey]) -> Optional[int]:
        for key in keys:
            x1, y1, x2, y2 = key.rect
            if x1 <= x <= x2 and y1 <= y <= y2:
                return key.note
        return None

    def _update_notes(self, touched_notes: Set[int], now: float) -> None:
        for note in touched_notes:
            if note not in self.active_notes:
                last = self.last_trigger_time.get(note, 0.0)
                if now - last >= self.note_cooldown_s:
                    self.playback.trigger_live_note_on(note, 100)
                    self.active_notes.add(note)
                    self.last_trigger_time[note] = now

        for note in list(self.active_notes):
            if note not in touched_notes:
                self.playback.trigger_live_note_off(note)
                self.active_notes.remove(note)
                self.last_trigger_time[note] = now

    def _release_all_notes(self) -> None:
        for note in list(self.active_notes):
            self.playback.trigger_live_note_off(note)
        self.active_notes.clear()

    def _make_blank_plane(self):
        return np.full((self.plane_height, self.plane_width, 3), (20, 24, 36), dtype=np.uint8)

    def _make_plane_keyboard(self, keys: List[VirtualKey]):
        plane = self._make_blank_plane()
        for key in [k for k in keys if not k.is_black]:
            x1, y1, x2, y2 = key.rect
            active = key.note in self.active_notes
            color = (0, 220, 255) if active else (240, 240, 240)
            cv2.rectangle(plane, (x1, y1), (x2, y2), color, -1)
            cv2.rectangle(plane, (x1, y1), (x2, y2), (30, 30, 30), 2)
            cv2.putText(plane, key.name, (x1 + 8, self.plane_height - 18), cv2.FONT_HERSHEY_SIMPLEX, 0.65, (20, 20, 20), 2)

        for key in [k for k in keys if k.is_black]:
            x1, y1, x2, y2 = key.rect
            active = key.note in self.active_notes
            color = (0, 180, 255) if active else (12, 12, 12)
            cv2.rectangle(plane, (x1, y1), (x2, y2), color, -1)
            cv2.rectangle(plane, (x1, y1), (x2, y2), (0, 0, 0), 2)
        return plane

    def _draw_keyboard_overlay_on_camera(self, frame, plane) -> None:
        if self.inverse_homography is None:
            return
        h, w = frame.shape[:2]
        warped_keyboard = cv2.warpPerspective(plane, self.inverse_homography, (w, h), flags=cv2.INTER_LINEAR)
        mask_gray = cv2.cvtColor(warped_keyboard, cv2.COLOR_BGR2GRAY)
        _, mask = cv2.threshold(mask_gray, 5, 255, cv2.THRESH_BINARY)
        mask = cv2.GaussianBlur(mask, (5, 5), 0)
        mask_f = (mask.astype(np.float32) / 255.0) * self.overlay_alpha
        mask_3 = cv2.merge([mask_f, mask_f, mask_f])
        frame[:] = np.clip(frame.astype(np.float32) * (1.0 - mask_3) + warped_keyboard.astype(np.float32) * mask_3, 0, 255).astype(np.uint8)

    def _draw_camera_debug(self, frame, fingers: Dict[str, Tuple[int, int]]) -> None:
        for idx, p in enumerate(self.calibration_points):
            cv2.circle(frame, p, 8, (0, 255, 255), -1)
            cv2.putText(frame, str(idx + 1), (p[0] + 8, p[1] - 8), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 255), 2)

        if len(self.calibration_points) == 4:
            pts = np.array(self.calibration_points, dtype=np.int32)
            cv2.polylines(frame, [pts], True, (0, 255, 255), 2)

        for fid, (x, y) in fingers.items():
            cv2.circle(frame, (x, y), 7, (0, 255, 0), -1)
            cv2.putText(frame, fid, (x + 8, y - 8), cv2.FONT_HERSHEY_SIMPLEX, 0.45, (0, 255, 0), 1)

        source_label = self.snapshot_url if self.frame_source == "snapshot" else f"camera:{self.camera_index}"
        msg1 = f"source:{source_label} | c calibrate | s save | l load | r reset | t top | q close"
        cv2.putText(frame, msg1[:120], (10, 28), cv2.FONT_HERSHEY_SIMPLEX, 0.55, (0, 255, 0), 2)
        cv2.putText(frame, "Click: top-left, top-right, bottom-right, bottom-left", (10, 56), cv2.FONT_HERSHEY_SIMPLEX, 0.62, (0, 255, 255), 2)

    def _handle_keys(self) -> None:
        key = cv2.waitKey(1) & 0xFF
        if key == ord("c"):
            self.clear_calibration()
        elif key == ord("s"):
            self.save_calibration()
        elif key == ord("l"):
            self.load_calibration()
        elif key == ord("r"):
            self._release_all_notes()
        elif key == ord("t"):
            self.show_top_view = not self.show_top_view
            if not self.show_top_view:
                try:
                    cv2.destroyWindow(self.plane_window_name)
                except Exception:
                    pass
        elif key == ord("q"):
            self.stop()
