import re
from app.ocr import read_grade_from_row

EXCLUDED_SUBJECT_KEYWORDS = [
    "COMMON GENERAL",
    "GENERAL ENGLISH",
]

ICT_PATTERNS = [
    r"\bICT\b",
    r"INFORMATION\s*(?:&|AND)?\s*COMM\w*\s*TECH\w*",
]

LEFT_LABELS = {
    "examination",
    "year",
    "name",
    "index number",
    "index no",
    "nic number",
    "nic",
    "district rank",
    "island rank",
    "z-score",
    "z score",
    "subject stream",
    "district",
}

GRADE_RE = re.compile(r"^(?:[ABCSFXW]|ABS)$", re.IGNORECASE)
TRAILING_GRADE_RE = re.compile(r"^(.+?)\s+([ABCSFXW]|ABS)$", re.IGNORECASE)


def _is_ict_subject(subject_name: str) -> bool:
    upper = subject_name.upper()
    return any(re.search(pattern, upper) for pattern in ICT_PATTERNS)


def _is_excluded_subject(subject_name: str) -> bool:
    upper = subject_name.upper()
    return any(keyword in upper for keyword in EXCLUDED_SUBJECT_KEYWORDS)


def _clean_subject_name(text: str) -> str:
    # Strip leading chevron/bullet characters like '>' or '-'
    cleaned = re.sub(r"^[>\-\u203a\u276f•·\s]+", "", text).strip()
    return cleaned


def _is_left_label(text: str) -> bool:
    cleaned = text.strip().lower().rstrip(":")
    return cleaned in LEFT_LABELS or any(
        cleaned.startswith(label + ":") for label in LEFT_LABELS
    )


def find_value_same_row(lines, labels, row_tol=35, max_x=None, exact_only=False):
    """Find the value to the right of a label on approximately the same row."""
    for i, line in enumerate(lines):
        text_lower = line["text"].strip().lower().rstrip(":")

        for label in labels:
            matched = (
                text_lower == label
                or text_lower.startswith(label + ":")
                or (not exact_only and text_lower.startswith(label + " "))
            )
            if not matched:
                continue

            # Check if value is in the same OCR box after the label
            parts = re.split(
                rf"^{re.escape(label)}\s*[:\-]?\s*",
                line["text"].strip(),
                maxsplit=1,
                flags=re.IGNORECASE,
            )
            if len(parts) > 1 and parts[1].strip():
                return parts[1].strip()

            # Look for an item on the same horizontal row to the right
            candidates = [
                item
                for item in lines
                if item["x"] > line["x"] + 15
                and abs(item["y"] - line["y"]) < row_tol
                and (max_x is None or item["x"] < max_x)
            ]
            if candidates:
                candidates.sort(key=lambda item: item["x"])
                return candidates[0]["text"].strip()

            # Fallback to next OCR line if not another label
            if i + 1 < len(lines):
                next_text = lines[i + 1]["text"].strip()
                if not _is_left_label(next_text):
                    return next_text

    return None


def _box_right_x(item) -> float:
    box = item.get("box")
    if box:
        return max(point[0] for point in box)
    return item["x"] + 100


def _box_height(item) -> float:
    box = item.get("box")
    if box:
        ys = [point[1] for point in box]
        return max(24.0, max(ys) - min(ys))
    return 40.0


def extract_subjects(lines, split_x, row_tol, image_path=None):
    """
    Extract (subject_name, grade) pairs from the DoE A/L result screenshot.
    Uses full-page OCR first, and falls back to cropping & recognizing the
    right-hand grade badge directly when PaddleOCR's detector skips a single letter.
    """
    # On 2-column desktop screenshots, subjects are strictly in the right half
    candidate_lines = (
        [item for item in lines if item["x"] >= split_x]
        if split_x is not None
        else lines
    )

    subjects = []
    used_grade_indices = set()

    for idx, item in enumerate(candidate_lines):
        raw_text = item["text"].strip()
        if not raw_text:
            continue

        # Skip standalone grade badges, chevrons, or pure numbers (like "2026" or "038")
        if GRADE_RE.fullmatch(raw_text) or re.fullmatch(r"[\d.\->\s]+", raw_text):
            continue

        if _is_left_label(raw_text):
            continue

        cleaned_name = _clean_subject_name(raw_text)
        if not cleaned_name or len(cleaned_name) < 3:
            continue

        upper_name = cleaned_name.upper()
        if "EXAMINATION" in upper_name or not re.search(r"[A-Z]{2,}", upper_name):
            continue

        # Case 1: Grade badge detected in a separate OCR box to the right on the same row
        grade_candidates = [
            (g_idx, g_item)
            for g_idx, g_item in enumerate(candidate_lines)
            if g_idx != idx
            and g_idx not in used_grade_indices
            and g_item["x"] > item["x"] + 20
            and abs(g_item["y"] - item["y"]) < row_tol
            and GRADE_RE.fullmatch(g_item["text"].strip())
        ]

        if grade_candidates:
            grade_candidates.sort(key=lambda pair: abs(pair[1]["y"] - item["y"]))
            g_idx, g_item = grade_candidates[0]
            used_grade_indices.add(g_idx)
            subjects.append(
                {
                    "y": item["y"],
                    "name": upper_name,
                    "grade": g_item["text"].strip().upper(),
                }
            )
            continue

        # Case 2: OCR merged the subject name and grade into one box (e.g. "PHYSICS A")
        trailing_match = TRAILING_GRADE_RE.match(upper_name)
        if trailing_match:
            subj_part = trailing_match.group(1).strip()
            grade_part = trailing_match.group(2).strip().upper()
            if len(subj_part) >= 3:
                subjects.append(
                    {
                        "y": item["y"],
                        "name": subj_part,
                        "grade": grade_part,
                    }
                )
                continue

        # Case 3: Subject name found, but PaddleOCR skipped the tiny grade badge.
        # Crop the right side of this row and run recognition-only OCR on the badge!
        grade_value = None
        if image_path and not _is_excluded_subject(upper_name):
            right_x = _box_right_x(item) + 20
            rec_text = read_grade_from_row(
                image_path,
                row_y=item["y"],
                start_x=right_x,
                row_height=max(44.0, _box_height(item) * 1.4),
            )
            if rec_text and GRADE_RE.fullmatch(rec_text):
                grade_value = rec_text

        subjects.append(
            {
                "y": item["y"],
                "name": upper_name,
                "grade": grade_value,
            }
        )

    subjects.sort(key=lambda s: s["y"])
    return subjects


def extract_student(lines, image_path=None):
    full_text = " ".join(item["text"] for item in lines)

    if lines:
        min_x = min(item["x"] for item in lines)
        max_x = max(item["x"] for item in lines)
        min_y = min(item["y"] for item in lines)
        max_y = max(item["y"] for item in lines)
        width = max_x - min_x
        height = max_y - min_y
        # Desktop screenshots are wide (2-column); mobile screenshots are tall (1-column)
        is_two_column = width > height * 1.15
        split_x = (min_x + width * 0.50) if is_two_column else None
        row_tol = max(40, height * 0.045)
    else:
        split_x = None
        row_tol = 40

    student_name = find_value_same_row(lines, ["name"], row_tol=row_tol, max_x=split_x)
    index_number = find_value_same_row(lines, ["index number", "index no"], row_tol=row_tol, max_x=split_x)
    nic_number = find_value_same_row(lines, ["nic number", "nic"], row_tol=row_tol, max_x=split_x)
    district_rank = find_value_same_row(lines, ["district rank"], row_tol=row_tol, max_x=split_x)
    island_rank = find_value_same_row(lines, ["island rank"], row_tol=row_tol, max_x=split_x)
    z_score = find_value_same_row(lines, ["z-score", "z score"], row_tol=row_tol, max_x=split_x)
    year = find_value_same_row(lines, ["year"], row_tol=row_tol, max_x=split_x)
    subject_stream = find_value_same_row(lines, ["subject stream"], row_tol=row_tol, max_x=split_x)
    # exact_only=True so "District" does NOT accidentally match "District Rank"
    district = find_value_same_row(lines, ["district"], row_tol=row_tol, max_x=split_x, exact_only=True)

    subjects = extract_subjects(lines, split_x=split_x, row_tol=row_tol, image_path=image_path)

    ict_grade = None
    other_subjects = []

    for subj in subjects:
        name = subj["name"]
        grade = subj["grade"]

        if _is_excluded_subject(name):
            continue

        if _is_ict_subject(name):
            ict_grade = grade
        else:
            other_subjects.append((name, grade))

    subject_1, mark_1 = other_subjects[0] if len(other_subjects) > 0 else (None, None)
    subject_2, mark_2 = other_subjects[1] if len(other_subjects) > 1 else (None, None)

    has_ict = ict_grade is not None
    if not ict_grade:
        ict_grade = "N/A"

    return {
        "student_name": student_name,
        "index_number": index_number,
        "nic_number": nic_number,
        "examination_year": year,
        "subject_stream": subject_stream,
        "z_score": z_score,
        "district_rank": district_rank,
        "island_rank": island_rank,
        "district": district,
        "ict_grade": ict_grade,
        "subject_1": subject_1,
        "mark_1": mark_1,
        "subject_2": subject_2,
        "mark_2": mark_2,
        "has_ict": has_ict,
        "raw_text": full_text,
    }
