import re
from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter

STREAM_SHEETS = ("Maths", "Commerce", "Arts", "ET", "BST")

HEADERS = [
    "Count",
    "Name",
    "NIC",
    "Index",
    "ICT",
    "Subject 1",
    "Mark 1",
    "Subject 2",
    "Mark 2",
    "Island Rank",
    "District Rank",
    "District",
    "Z-Score",
]

TOP_RANK_HEADERS = [
    "Count",
    "Name",
    "Stream",
    "NIC",
    "Index",
    "ICT",
    "Island Rank",
    "District Rank",
    "District",
    "Z-Score",
]


def map_stream_tab(raw_stream):
    s = re.sub(r"\s+", " ", str(raw_stream or "").strip()).upper()
    if not s:
        return "Other"
    if "PHYSICAL SCIENCE" in s or "MATH" in s:
        return "Maths"
    if "COMMERCE" in s:
        return "Commerce"
    if "ENGINEERING TECH" in s or s == "ET":
        return "ET"
    if "BIO SYSTEM" in s or "BIOSYSTEM" in s or s == "BST":
        return "BST"
    if "ARTS" in s:
        return "Arts"
    return "Other"


def _parse_int(val):
    if val is None:
        return None
    s = re.sub(r"[,\s]", "", str(val).strip())
    if re.fullmatch(r"\d+", s):
        return int(s)
    return None


def _parse_float(val):
    if val is None:
        return None
    s = re.sub(r"\s+", "", str(val).strip())
    if not s:
        return None
    try:
        return float(s)
    except ValueError:
        return None


def _style_sheet(sheet, text_cols=(3, 4)):
    header_fill = PatternFill("solid", fgColor="E2EFDA")
    header_font = Font(bold=True, color="000000")

    for cell in sheet[1]:
        cell.font = header_font
        cell.fill = header_fill
        cell.alignment = Alignment(horizontal="center", vertical="center")

    for row in range(2, sheet.max_row + 1):
        for col in text_cols:
            sheet.cell(row, col).number_format = "@"

    for column in sheet.columns:
        max_length = max(len(str(cell.value or "")) for cell in column)
        col_letter = get_column_letter(column[0].column)
        sheet.column_dimensions[col_letter].width = min(max(max_length + 4, 12), 35)

    sheet.freeze_panes = "C2"
    sheet.auto_filter.ref = sheet.dimensions


def generate_excel(students, output_path):
    workbook = Workbook()
    # Remove default sheet; we create the exact template tabs
    workbook.remove(workbook.active)

    # Deduplicate by normalized name or NIC
    seen_keys = set()
    unique_students = []
    for student in students:
        norm_name = " ".join(str(student.get("student_name") or "").strip().upper().split())
        norm_nic = re.sub(r"\s+", "", str(student.get("nic_number") or "").strip()).upper()
        key = norm_nic or norm_name
        if key:
            if key in seen_keys:
                continue
            seen_keys.add(key)
        unique_students.append(student)

    def rank_key(student):
        ir = _parse_int(student.get("island_rank"))
        dr = _parse_int(student.get("district_rank"))
        return (
            ir if ir is not None else 10**9,
            dr if dr is not None else 10**9,
        )

    grouped = {s: [] for s in STREAM_SHEETS}
    other_students = []
    for st in unique_students:
        tab = map_stream_tab(st.get("subject_stream"))
        if tab in grouped:
            grouped[tab].append(st)
        else:
            other_students.append(st)

    top_rank_rows = []

    # 1. Create the 5 stream tabs: Maths, Commerce, Arts, ET, BST
    for stream_name in STREAM_SHEETS:
        ws = workbook.create_sheet(title=stream_name)
        ws.append(HEADERS)

        stream_list = sorted(grouped[stream_name], key=rank_key)
        for idx, st in enumerate(stream_list, start=1):
            ir = _parse_int(st.get("island_rank"))
            dr = _parse_int(st.get("district_rank"))
            z = _parse_float(st.get("z_score"))

            ws.append([
                idx,
                st.get("student_name") or "",
                str(st.get("nic_number") or ""),
                str(st.get("index_number") or ""),
                st.get("ict_grade") or "",
                st.get("subject_1") or "",
                st.get("mark_1") or "",
                st.get("subject_2") or "",
                st.get("mark_2") or "",
                ir if ir is not None else (st.get("island_rank") or ""),
                dr if dr is not None else (st.get("district_rank") or ""),
                st.get("district") or "",
                round(z, 4) if z is not None else (st.get("z_score") or ""),
            ])

            # Check TOP RANK criteria (Island Rank <= 100 OR District Rank <= 10 OR Maths Z >= 2.5)
            qualifies = (
                (ir is not None and 1 <= ir <= 100)
                or (dr is not None and 1 <= dr <= 10)
                or (stream_name == "Maths" and z is not None and z >= 2.5)
            )
            if qualifies:
                top_rank_rows.append((stream_name, st, ir, dr, z))

        _style_sheet(ws, text_cols=(3, 4))

    # Optional Other tab if any student has an unmapped stream
    if other_students:
        ws_other = workbook.create_sheet(title="Other")
        ws_other.append(HEADERS + ["Subject Stream"])
        for idx, st in enumerate(sorted(other_students, key=rank_key), start=1):
            ws_other.append([
                idx,
                st.get("student_name") or "",
                str(st.get("nic_number") or ""),
                str(st.get("index_number") or ""),
                st.get("ict_grade") or "",
                st.get("subject_1") or "",
                st.get("mark_1") or "",
                st.get("subject_2") or "",
                st.get("mark_2") or "",
                st.get("island_rank") or "",
                st.get("district_rank") or "",
                st.get("district") or "",
                st.get("z_score") or "",
                st.get("subject_stream") or "",
            ])
        _style_sheet(ws_other, text_cols=(3, 4))

    # 2. Create TOP RANK tab
    ws_top = workbook.create_sheet(title="TOP RANK")
    ws_top.append(TOP_RANK_HEADERS)
    for idx, (stream_name, st, ir, dr, z) in enumerate(top_rank_rows, start=1):
        ws_top.append([
            idx,
            st.get("student_name") or "",
            stream_name,
            str(st.get("nic_number") or ""),
            str(st.get("index_number") or ""),
            st.get("ict_grade") or "",
            ir if ir is not None else "",
            dr if dr is not None else "",
            st.get("district") or "",
            round(z, 4) if z is not None else "",
        ])
    _style_sheet(ws_top, text_cols=(4, 5))

    # 3. Create SETTINGS / Summary tab
    ws_set = workbook.create_sheet(title="SETTINGS")
    ws_set.append(["Maximum Island Rank", 100])
    ws_set.append(["Maximum District Rank", 10])
    ws_set.append(["Minimum Maths Z-Score", 2.5])
    ws_set.append([])
    ws_set.append(["Stream", "Students", "In TOP RANK"])
    for row_idx, stream_name in enumerate(STREAM_SHEETS, start=6):
        ws_set.append([
            stream_name,
            f"=COUNTA({stream_name}!B2:B1000)",
            f'=COUNTIF(\'TOP RANK\'!C:C,"{stream_name}")',
        ])
    ws_set.append(["Total", "=SUM(B6:B10)", "=SUM(C6:C10)"])

    for cell in ws_set[5]:
        cell.font = Font(bold=True)
        cell.fill = PatternFill("solid", fgColor="E2EFDA")
    for col in ("A", "B", "C"):
        ws_set.column_dimensions[col].width = 22

    workbook.save(output_path)
    return output_path
