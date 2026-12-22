import os
import json
import sqlite3
import uuid

from fastapi import FastAPI, UploadFile, File, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse

from app.ocr import extract_text
from app.extractor import extract_student
from app.excel import generate_excel
from app.watcher import ScreenshotWatcher
from app.roster import (
    build_nic_to_district_map,
    compute_roster_breakdown,
    generate_missing_excel,
    normalize_nic,
    parse_roster_file,
)


app = FastAPI(
    title="Sri Lankan A/L ICT Results System",
    version="1.0.0"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:3000",
        "http://127.0.0.1:3000",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"]
)

BASE_DIR = os.path.dirname(
    os.path.dirname(os.path.abspath(__file__))
)

UPLOAD_DIR = os.path.join(BASE_DIR, "uploads")
EXPORT_DIR = os.path.join(BASE_DIR, "exports")
DB_PATH = os.path.join(BASE_DIR, "results.db")

os.makedirs(UPLOAD_DIR, exist_ok=True)
os.makedirs(EXPORT_DIR, exist_ok=True)


def get_connection():
    return sqlite3.connect(DB_PATH)


def initialize_database():
    with get_connection() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS results (
                id TEXT PRIMARY KEY,
                image_name TEXT,
                image_path TEXT,
                student_data TEXT NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS student_roster (
                id INTEGER PRIMARY KEY CHECK (id = 1),
                filename TEXT NOT NULL,
                headers TEXT NOT NULL,
                rows TEXT NOT NULL,
                uploaded_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)


initialize_database()


@app.get("/")
def home():
    return {
        "message": "A/L ICT Results Extraction API",
        "status": "running"
    }


def normalize_name(name):
    if not name:
        return ""
    return " ".join(str(name).strip().upper().split())


screenshot_watcher = ScreenshotWatcher(
    upload_dir=UPLOAD_DIR,
    get_connection=get_connection,
    normalize_name=normalize_name,
)


@app.post("/api/watch/start")
def start_watch():
    return screenshot_watcher.start()


@app.post("/api/watch/stop")
def stop_watch():
    return screenshot_watcher.stop()


@app.get("/api/watch/status")
def watch_status():
    return screenshot_watcher.status()


@app.post("/api/upload")
async def upload_results(
    files: list[UploadFile] = File(...)
):
    results = []

    with get_connection() as conn:
        existing_rows = conn.execute(
            "SELECT student_data FROM results"
        ).fetchall()

    existing_names = {
        normalize_name(json.loads(row[0]).get("student_name"))
        for row in existing_rows
    }
    existing_names.discard("")

    for file in files:

        extension = os.path.splitext(
            file.filename or ""
        )[1].lower()

        if extension not in [".jpg", ".jpeg", ".png"]:
            results.append({
                "filename": file.filename,
                "error": "Unsupported image format"
            })
            continue

        result_id = str(uuid.uuid4())

        image_path = os.path.join(
            UPLOAD_DIR,
            result_id + extension
        )

        content = await file.read()

        if len(content) > 10 * 1024 * 1024:
            results.append({
                "filename": file.filename,
                "error": "Image exceeds 10 MB"
            })
            continue

        with open(image_path, "wb") as image:
            image.write(content)

        try:
            ocr_lines = extract_text(image_path)

            student = extract_student(ocr_lines, image_path=image_path)

            norm_name = normalize_name(student.get("student_name"))
            if norm_name and norm_name in existing_names:
                if os.path.exists(image_path):
                    os.remove(image_path)
                results.append({
                    "filename": file.filename,
                    "error": f"Duplicate student name: {student.get('student_name')}"
                })
                continue

            if norm_name:
                existing_names.add(norm_name)

            student["id"] = result_id
            student["image_name"] = file.filename

            with get_connection() as conn:
                conn.execute(
                    """
                    INSERT INTO results
                    (id, image_name, image_path, student_data)
                    VALUES (?, ?, ?, ?)
                    """,
                    (
                        result_id,
                        file.filename,
                        image_path,
                        json.dumps(student)
                    )
                )

            results.append(student)

        except Exception as error:
            results.append({
                "filename": file.filename,
                "error": str(error)
            })

    return {
        "total_uploaded": len(files),
        "results": results
    }


def _enrich_students_with_roster_district(students: list[dict]) -> list[dict]:
    with get_connection() as conn:
        roster_row = conn.execute(
            "SELECT headers, rows FROM student_roster WHERE id = 1"
        ).fetchone()
    if not roster_row:
        return students

    headers = json.loads(roster_row[0])
    rows = json.loads(roster_row[1])
    nic_to_district = build_nic_to_district_map(headers, rows)
    if not nic_to_district:
        return students

    for st in students:
        if not (st.get("district") or "").strip():
            nic = normalize_nic(st.get("nic_number"))
            if nic and nic in nic_to_district:
                st["district"] = nic_to_district[nic]
    return students


@app.get("/api/results")
def get_results():

    with get_connection() as conn:
        rows = conn.execute(
            "SELECT student_data FROM results"
        ).fetchall()

    students = _enrich_students_with_roster_district([
        json.loads(row[0])
        for row in rows
    ])

    return {
        "total": len(students),
        "ict_students": sum(
            1 for s in students if s.get("has_ict")
        ),
        "results": students
    }


@app.delete("/api/results/{result_id}")
def delete_single_result(result_id: str):
    with get_connection() as conn:
        row = conn.execute(
            "SELECT image_path FROM results WHERE id = ?",
            (result_id,),
        ).fetchone()
        if not row:
            raise HTTPException(status_code=404, detail="Result not found")
        conn.execute("DELETE FROM results WHERE id = ?", (result_id,))

    image_path = row[0]
    for path in [image_path, f"{image_path}_processed.png", f"{image_path}_processed.jpg"]:
        if path and os.path.exists(path):
            try:
                os.remove(path)
            except OSError:
                pass

    return {"message": "Result deleted", "id": result_id}


@app.delete("/api/results")
def clear_results():
    with get_connection() as conn:
        rows = conn.execute(
            "SELECT image_path FROM results"
        ).fetchall()
        conn.execute("DELETE FROM results")

    for (image_path,) in rows:
        for path in [image_path, f"{image_path}_processed.png", f"{image_path}_processed.jpg"]:
            if path and os.path.exists(path):
                try:
                    os.remove(path)
                except OSError:
                    pass

    return {"message": "All results cleared"}


@app.get("/api/dashboard")
def dashboard():

    with get_connection() as conn:
        rows = conn.execute(
            "SELECT student_data FROM results"
        ).fetchall()

    students = [
        json.loads(row[0]) for row in rows
    ]

    grades = ["A", "B", "C", "S", "F"]

    return {
        "total_results": len(students),
        "ict_students": sum(
            1 for s in students if s.get("has_ict")
        ),
        "non_ict_students": sum(
            1 for s in students if not s.get("has_ict")
        ),
        "grades": {
            grade: sum(
                1 for s in students
                if s.get("ict_grade") == grade
            )
            for grade in grades
        }
    }


@app.get("/api/export")
def export_results():

    with get_connection() as conn:
        rows = conn.execute(
            "SELECT student_data FROM results"
        ).fetchall()

    students = _enrich_students_with_roster_district([
        json.loads(row[0]) for row in rows
    ])

    output_path = os.path.join(
        EXPORT_DIR,
        "Sri_Lanka_AL_2025_ICT_Results.xlsx"
    )

    generate_excel(students, output_path)

    return FileResponse(
        output_path,
        filename="Sri_Lanka_AL_2025_ICT_Results.xlsx",
        media_type=(
            "application/vnd.openxmlformats-officedocument."
            "spreadsheetml.sheet"
        )
    )


def _get_roster_status_payload():
    with get_connection() as conn:
        roster_row = conn.execute(
            "SELECT filename, headers, rows FROM student_roster WHERE id = 1"
        ).fetchone()
        result_rows = conn.execute("SELECT student_data FROM results").fetchall()

    if not roster_row:
        return {
            "loaded": False,
            "filename": None,
            "nic_column": None,
            "total_students": 0,
            "matched_count": 0,
            "null_nic_count": 0,
            "missing_ss_count": 0,
        }

    filename, headers_json, rows_json = roster_row
    headers = json.loads(headers_json)
    rows = json.loads(rows_json)
    extracted = [json.loads(r[0]) for r in result_rows]
    breakdown = compute_roster_breakdown(headers, rows, extracted)

    return {
        "loaded": True,
        "filename": filename,
        "nic_column": breakdown["nic_column"],
        "total_students": breakdown["total_students"],
        "matched_count": breakdown["matched_count"],
        "null_nic_count": breakdown["null_nic_count"],
        "missing_ss_count": breakdown["missing_ss_count"],
    }


@app.post("/api/roster/upload")
async def upload_roster(file: UploadFile = File(...)):
    content = await file.read()
    try:
        headers, rows = parse_roster_file(file.filename or "", content)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    except Exception as exc:
        raise HTTPException(status_code=400, detail=f"Failed to read sheet: {exc}")

    if not headers or not rows:
        raise HTTPException(status_code=400, detail="Uploaded sheet has no data rows.")

    with get_connection() as conn:
        conn.execute(
            """
            INSERT INTO student_roster (id, filename, headers, rows)
            VALUES (1, ?, ?, ?)
            ON CONFLICT(id) DO UPDATE SET
                filename = excluded.filename,
                headers = excluded.headers,
                rows = excluded.rows,
                uploaded_at = CURRENT_TIMESTAMP
            """,
            (file.filename or "students.xlsx", json.dumps(headers), json.dumps(rows)),
        )

    return _get_roster_status_payload()


@app.get("/api/roster/status")
def get_roster_status():
    return _get_roster_status_payload()


@app.delete("/api/roster")
def clear_roster():
    with get_connection() as conn:
        conn.execute("DELETE FROM student_roster WHERE id = 1")
    return {"message": "Student sheet cleared"}


@app.get("/api/roster/export-missing")
def export_missing_students():
    with get_connection() as conn:
        roster_row = conn.execute(
            "SELECT filename, headers, rows FROM student_roster WHERE id = 1"
        ).fetchone()
        result_rows = conn.execute("SELECT student_data FROM results").fetchall()

    if not roster_row:
        raise HTTPException(status_code=404, detail="No student sheet uploaded yet.")

    _, headers_json, rows_json = roster_row
    headers = json.loads(headers_json)
    rows = json.loads(rows_json)
    extracted = [json.loads(r[0]) for r in result_rows]
    breakdown = compute_roster_breakdown(headers, rows, extracted)

    output_path = os.path.join(EXPORT_DIR, "Missing_Students_Report.xlsx")
    generate_missing_excel(
        headers,
        breakdown["null_nic_rows"],
        breakdown["missing_ss_rows"],
        output_path,
    )

    return FileResponse(
        output_path,
        filename="Missing_Students_Report.xlsx",
        media_type=(
            "application/vnd.openxmlformats-officedocument."
            "spreadsheetml.sheet"
        ),
    )