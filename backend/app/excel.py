from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment
from openpyxl.utils import get_column_letter


def generate_excel(students, output_path):

    workbook = Workbook()
    sheet = workbook.active

    sheet.title = "ICT Results"

    headers = [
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
        "Subject Stream",
    ]

    sheet.append(headers)

    # Include all extracted students, skipping duplicate names.
    seen_names = set()
    export_students = []
    for student in students:
        norm_name = " ".join(str(student.get("student_name") or "").strip().upper().split())
        if norm_name:
            if norm_name in seen_names:
                continue
            seen_names.add(norm_name)
        export_students.append(student)

    def rank_key(student):
        try:
            return float(student["island_rank"])
        except (ValueError, TypeError):
            return float("inf")

    export_students.sort(key=rank_key)

    for number, student in enumerate(export_students, start=1):

        sheet.append([
            number,
            student.get("student_name"),
            student.get("nic_number"),
            student.get("index_number"),
            student.get("ict_grade") or "N/A",
            student.get("subject_1"),
            student.get("mark_1"),
            student.get("subject_2"),
            student.get("mark_2"),
            student.get("island_rank"),
            student.get("district_rank"),
            student.get("district"),
            student.get("z_score"),
            student.get("subject_stream"),
        ])

    # Header styling
    for cell in sheet[1]:
        cell.font = Font(
            bold=True,
            color="000000"
        )
        cell.fill = PatternFill(
            "solid",
            fgColor="E2EFDA"
        )
        cell.alignment = Alignment(
            horizontal="center"
        )

    # Preserve NIC (col 3) and Index (col 4) as text.
    for row in range(2, sheet.max_row + 1):
        for col in [3, 4]:
            sheet.cell(row, col).number_format = "@"

    # Automatic column widths
    for column in sheet.columns:
        max_length = max(
            len(str(cell.value or ""))
            for cell in column
        )

        column_letter = get_column_letter(
            column[0].column
        )

        sheet.column_dimensions[
            column_letter
        ].width = min(max_length + 4, 35)

    sheet.freeze_panes = "A2"
    sheet.auto_filter.ref = sheet.dimensions

    workbook.save(output_path)

    return output_path
