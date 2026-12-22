import hashlib
import io
import json
import os
import threading
import time
import uuid
from datetime import datetime
from typing import Callable, Optional

from app.ocr import extract_text
from app.extractor import extract_student

try:
    from PIL import Image, ImageGrab
except ImportError:
    Image = None
    ImageGrab = None


class ScreenshotWatcher:
    """
    Watches Windows clipboard images (Win+Shift+S / PrtScn) and the
    Pictures/Screenshots folder (Win+PrtScn / Snipping Tool auto-save).
    Whenever a new screenshot is detected, it automatically runs OCR,
    extracts the student result, and inserts it into SQLite.
    """

    def __init__(
        self,
        upload_dir: str,
        get_connection: Callable,
        normalize_name: Callable[[Optional[str]], str],
        watch_dir: Optional[str] = None,
    ):
        self.upload_dir = upload_dir
        self.get_connection = get_connection
        self.normalize_name = normalize_name

        home = os.path.expanduser("~")
        env_watch_dir = os.environ.get("SCREENSHOT_WATCH_DIR")
        candidate_dirs = [
            watch_dir,
            env_watch_dir,
            os.path.join(home, "Pictures", "Screenshots"),
            os.path.join(home, "OneDrive", "Pictures", "Screenshots"),
        ]
        self.watch_dirs: list[str] = []
        for d in candidate_dirs:
            if d and d not in self.watch_dirs:
                self.watch_dirs.append(d)
        self.watch_dir = next(
            (d for d in self.watch_dirs if os.path.isdir(d)),
            self.watch_dirs[0],
        )

        self._lock = threading.Lock()
        self._stop_event = threading.Event()
        self._thread: Optional[threading.Thread] = None

        self._active = False
        self._processed_count = 0
        self._seen_hashes: set[str] = set()
        self._seen_files: set[str] = set()
        self._recent_events: list[dict] = []

    def _snapshot_initial_state(self) -> None:
        """Record existing clipboard image and folder files so we only process NEW screenshots."""
        self._seen_files.clear()
        for folder in self.watch_dirs:
            if os.path.isdir(folder):
                try:
                    for name in os.listdir(folder):
                        if name.lower().endswith((".png", ".jpg", ".jpeg")):
                            self._seen_files.add(os.path.join(folder, name))
                except OSError:
                    pass

        # Ignore whatever image is already in clipboard before watch mode started
        clip_bytes = self._grab_clipboard_png_bytes()
        if clip_bytes:
            self._seen_hashes.add(hashlib.sha256(clip_bytes).hexdigest())

    @staticmethod
    def _grab_clipboard_png_bytes() -> Optional[bytes]:
        if ImageGrab is None or Image is None:
            return None
        try:
            data = ImageGrab.grabclipboard()
        except Exception:
            return None

        if isinstance(data, Image.Image):
            buf = io.BytesIO()
            data.save(buf, format="PNG")
            return buf.getvalue()
        return None

    def _record_event(
        self,
        status: str,
        message: str,
        filename: str,
        student_name: Optional[str] = None,
        result_id: Optional[str] = None,
    ) -> None:
        event = {
            "status": status,
            "message": message,
            "filename": filename,
            "student_name": student_name,
            "result_id": result_id,
            "timestamp": datetime.now().strftime("%H:%M:%S"),
        }
        with self._lock:
            self._recent_events.insert(0, event)
            self._recent_events = self._recent_events[:10]
            if status == "success":
                self._processed_count += 1

    def _process_image_bytes(self, content: bytes, source_name: str, ext: str = ".png") -> None:
        img_hash = hashlib.sha256(content).hexdigest()
        if img_hash in self._seen_hashes:
            return
        self._seen_hashes.add(img_hash)

        if len(content) > 10 * 1024 * 1024:
            self._record_event("error", "Screenshot exceeds 10 MB", source_name)
            return

        result_id = str(uuid.uuid4())
        image_path = os.path.join(self.upload_dir, result_id + ext)

        try:
            with open(image_path, "wb") as f:
                f.write(content)

            ocr_lines = extract_text(image_path)
            student = extract_student(ocr_lines, image_path=image_path)

            with self.get_connection() as conn:
                existing_rows = conn.execute("SELECT student_data FROM results").fetchall()

            existing_names = {
                self.normalize_name(json.loads(row[0]).get("student_name"))
                for row in existing_rows
            }
            existing_names.discard("")

            norm_name = self.normalize_name(student.get("student_name"))
            if norm_name and norm_name in existing_names:
                if os.path.exists(image_path):
                    os.remove(image_path)
                self._record_event(
                    "duplicate",
                    f"Duplicate student: {student.get('student_name')}",
                    source_name,
                    student.get("student_name"),
                )
                return

            student["id"] = result_id
            student["image_name"] = source_name

            with self.get_connection() as conn:
                conn.execute(
                    """
                    INSERT INTO results
                    (id, image_name, image_path, student_data)
                    VALUES (?, ?, ?, ?)
                    """,
                    (result_id, source_name, image_path, json.dumps(student)),
                )

            self._record_event(
                "success",
                f"Added {student.get('student_name') or 'Unknown student'}",
                source_name,
                student.get("student_name"),
                result_id=result_id,
            )
        except Exception as exc:
            if os.path.exists(image_path):
                try:
                    os.remove(image_path)
                except OSError:
                    pass
            self._record_event("error", str(exc), source_name)

    def _run_loop(self) -> None:
        while not self._stop_event.is_set():
            # 1. Check Windows clipboard for new screenshot
            clip_bytes = self._grab_clipboard_png_bytes()
            if clip_bytes:
                ts = datetime.now().strftime("%Y%m%d_%H%M%S")
                self._process_image_bytes(clip_bytes, f"clipboard_{ts}.png", ".png")

            # 2. Check all Screenshots folders for newly saved files
            for folder in self.watch_dirs:
                if not os.path.isdir(folder):
                    continue
                try:
                    for name in sorted(os.listdir(folder)):
                        full_path = os.path.join(folder, name)
                        if full_path in self._seen_files:
                            continue
                        ext = os.path.splitext(name)[1].lower()
                        if ext not in (".png", ".jpg", ".jpeg"):
                            continue
                        self._seen_files.add(full_path)
                        # Brief wait so Windows finishes flushing the file
                        time.sleep(0.4)
                        try:
                            with open(full_path, "rb") as f:
                                content = f.read()
                            if content:
                                self._process_image_bytes(content, name, ext)
                        except OSError:
                            pass
                except OSError:
                    pass

            self._stop_event.wait(1.0)

    def start(self) -> dict:
        with self._lock:
            if self._active and self._thread and self._thread.is_alive():
                return self.status()
            self._stop_event.clear()
            self._snapshot_initial_state()
            self._active = True
            self._thread = threading.Thread(target=self._run_loop, daemon=True)
            self._thread.start()
        return self.status()

    def stop(self) -> dict:
        with self._lock:
            self._active = False
            self._stop_event.set()
        return self.status()

    def status(self) -> dict:
        with self._lock:
            return {
                "active": self._active,
                "processed_count": self._processed_count,
                "watch_dir": self.watch_dir,
                "clipboard_supported": ImageGrab is not None,
                "last_event": self._recent_events[0] if self._recent_events else None,
                "recent_events": list(self._recent_events),
            }
