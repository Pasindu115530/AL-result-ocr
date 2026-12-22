import csv
import io
import json
import os
import re
from typing import Any

from openpyxl import Workbook, load_workbook
from openpyxl.styles import Alignment, Font, PatternFill


def normalize_nic(val: Any) -> str:
    if val is None:
        return ""
    s = str(val).strip()
    if not s or s.lower() in ("none", "null", "nan", "-"):
        return ""
    # Excel often stores 12-digit NICs as floats like 200576103209.0
    if re.fullmatch(r"\d+\.0+", s):
        s = s.split(".")[0]
    return re.sub(r"\s+", "", s).upper()


def _clean_cell_value(val: Any) -> str:
    if val is None:
        return ""
    s = str(val).strip()
    if re.fullmatch(r"\d+\.0+", s):
        return s.split(".")[0]
    return s


def parse_roster_file(filename: str, content: bytes) -> tuple[list[str], list[dict[str, str]]]:
    ext = os.path.splitext(filename or "")[1].lower()
    if ext == ".csv":
        text = content.decode("utf-8-sig", errors="replace")
        reader = csv.DictReader(io.StringIO(text))
        headers = [h.strip() for h in (reader.fieldnames or []) if h and h.strip()]
        rows: list[dict[str, str]] = []
        for raw_row in reader:
            row = {h: _clean_cell_value(raw_row.get(h, "")) for h in headers}
            if any(v for v in row.values()):
                rows.append(row)
        return headers, rows

    if ext in (".xlsx", ".xlsm"):
        wb = load_workbook(io.BytesIO(content), data_only=True)
        ws = wb.active
        all_rows = list(ws.iter_rows(values_only=True))
        if not all_rows:
            return [], []

        raw_headers = all_rows[0]
        headers = [
            _clean_cell_value(h) if _clean_cell_value(h) else f"column_{i + 1}"
            for i, h in enumerate(raw_headers)
        ]
        # Trim trailing empty synthetic columns if all values are empty
        rows = []
        for raw_row in all_rows[1:]:
            row_dict = {}
            has_data = False
            for i, h in enumerate(headers):
                val = _clean_cell_value(raw_row[i]) if i < len(raw_row) else ""
                if val:
                    has_data = True
                row_dict[h] = val
            if has_data:
                rows.append(row_dict)
        return headers, rows

    raise ValueError("Unsupported file format. Please upload .xlsx or .csv")


def find_nic_column(headers: list[str]) -> str:
    preferred = ["id_number", "nic", "nic_number", "id number", "nic no", "national_id"]
    lower_map = {h.strip().lower(): h for h in headers}
    for key in preferred:
        if key in lower_map:
            return lower_map[key]
    for h in headers:
        hl = h.strip().lower()
        if "nic" in hl or "id_number" in hl:
            return h
    return ""


def find_district_column(headers: list[str]) -> str:
    preferred = ["district", "student_district", "exam_district"]
    lower_map = {h.strip().lower(): h for h in headers}
    for key in preferred:
        if key in lower_map:
            return lower_map[key]
    for h in headers:
        if "district" in h.strip().lower():
            return h
    return ""


def build_nic_to_district_map(
    headers: list[str], rows: list[dict[str, str]]
) -> dict[str, str]:
    nic_col = find_nic_column(headers)
    dist_col = find_district_column(headers)
    if not nic_col or not dist_col:
        return {}
    mapping: dict[str, str] = {}
    for row in rows:
        nic = normalize_nic(row.get(nic_col, ""))
        dist = _clean_cell_value(row.get(dist_col, ""))
        if nic and dist:
            mapping[nic] = dist
    return mapping


def compute_roster_breakdown(
    headers: list[str],
    rows: list[dict[str, str]],
    extracted_students: list[dict[str, Any]],
) -> dict[str, Any]:
    nic_col = find_nic_column(headers)
    extracted_nics = {
        normalize_nic(s.get("nic_number"))
        for s in extracted_students
        if normalize_nic(s.get("nic_number"))
    }

    matched_rows = []
    null_nic_rows = []
    missing_ss_rows = []

    for row in rows:
        nic_val = normalize_nic(row.get(nic_col, "")) if nic_col else ""
        if not nic_val:
            null_nic_rows.append(row)
        elif nic_val in extracted_nics:
            matched_rows.append(row)
        else:
            missing_ss_rows.append(row)

    return {
        "nic_column": nic_col,
        "total_students": len(rows),
        "matched_count": len(matched_rows),
        "null_nic_count": len(null_nic_rows),
        "missing_ss_count": len(missing_ss_rows),
        "null_nic_rows": null_nic_rows,
        "missing_ss_rows": missing_ss_rows,
    }


def _write_sheet(ws, headers: list[str], rows: list[dict[str, str]]) -> None:
    header_fill = PatternFill(start_color="1F4E78", end_color="1F4E78", fill_type="solid")
    header_font = Font(color="FFFFFF", bold=True)

    ws.append(headers)
    for cell in ws[1]:
        cell.fill = header_fill
        cell.font = header_font
        cell.alignment = Alignment(horizontal="center", vertical="center")

    for row in rows:
        ws.append([row.get(h, "") for h in headers])

    for col_cells in ws.columns:
        max_len = 0
        col_letter = col_cells[0].column_letter
        for cell in col_cells:
            val_len = len(str(cell.value or ""))
            if val_len > max_len:
                max_len = val_len
        ws.column_dimensions[col_letter].width = min(max(max_len + 3, 12), 40)


def generate_missing_excel(
    headers: list[str],
    null_nic_rows: list[dict[str, str]],
    missing_ss_rows: list[dict[str, str]],
    output_path: str,
) -> None:
    wb = Workbook()

    # Sheet 1: All Missing (combined with Status column)
    ws_all = wb.active
    ws_all.title = "All Missing"
    all_headers = ["missing_reason"] + headers
    all_rows = [
        {"missing_reason": "Null ID Number", **r} for r in null_nic_rows
    ] + [
        {"missing_reason": "No Screenshot", **r} for r in missing_ss_rows
    ]
    _write_sheet(ws_all, all_headers, all_rows)

    # Sheet 2: Null ID Number only
    ws_null = wb.create_sheet(title="Null ID Number")
    _write_sheet(ws_null, headers, null_nic_rows)

    # Sheet 3: No Screenshot only
    ws_no_ss = wb.create_sheet(title="No Screenshot")
    _write_sheet(ws_no_ss, headers, missing_ss_rows)

    wb.save(output_path)
