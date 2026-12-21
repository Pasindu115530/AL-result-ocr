from paddleocr import PaddleOCR
import cv2
import numpy as np

ocr_engine = PaddleOCR(
    use_angle_cls=True,
    lang="en",
    show_log=False,
    det_db_box_thresh=0.25,
    det_db_unclip_ratio=2.0,
)


def _preprocess_image(image_path: str):
    image = cv2.imread(image_path)
    if image is None:
        raise ValueError("Unable to read image")

    upscaled = cv2.resize(
        image,
        None,
        fx=2.0,
        fy=2.0,
        interpolation=cv2.INTER_CUBIC,
    )
    gray = cv2.cvtColor(upscaled, cv2.COLOR_BGR2GRAY)
    return gray


def extract_text(image_path: str):
    gray = _preprocess_image(image_path)

    processed_path = image_path + "_processed.png"
    cv2.imwrite(processed_path, gray)

    result = ocr_engine.ocr(
        processed_path,
        cls=True,
    )

    extracted = []

    if not result or not result[0]:
        return extracted

    for item in result[0]:
        box = item[0]
        text = item[1][0]
        confidence = float(item[1][1])

        center_y = sum(point[1] for point in box) / 4
        center_x = sum(point[0] for point in box) / 4

        extracted.append(
            {
                "text": text.strip(),
                "confidence": confidence,
                "x": center_x,
                "y": center_y,
                "box": box,
            }
        )

    return extracted


def read_grade_from_row(image_path: str, row_y: float, start_x: float, row_height: float = 48.0):
    """
    Fallback recognizer for tiny single-letter grade badges (A/B/C/S/F)
    that PaddleOCR's full-page detector sometimes skips.
    Uses connected components to isolate only the grade letter (ignoring
    borders/scrollbars at the right edge of the screenshot) and runs
    recognition-only mode (det=False, rec=True).
    """
    processed_path = image_path + "_processed.png"
    gray = cv2.imread(processed_path, cv2.IMREAD_GRAYSCALE)
    if gray is None:
        gray = _preprocess_image(image_path)

    h, w = gray.shape[:2]
    y1 = max(0, int(row_y - row_height * 0.7))
    y2 = min(h, int(row_y + row_height * 0.7))
    x1 = max(0, int(start_x))
    x2 = w

    if y2 <= y1 or x2 <= x1:
        return None

    strip = gray[y1:y2, x1:x2]

    # Find dark text pixels (grade letter) inside the right-hand strip
    binary = (strip < 170).astype(np.uint8)
    num_labels, _, stats, _ = cv2.connectedComponentsWithStats(binary, connectivity=8)

    strip_h, strip_w = strip.shape[:2]
    letter_boxes = []

    for label_id in range(1, num_labels):
        cx, cy, cw, ch, area = stats[label_id]
        # Skip noise, tiny specks, and tall vertical borders/scrollbars at the right edge
        if area < 15:
            continue
        if ch < 10 or ch > strip_h * 0.85:
            continue
        if cw < 4 or cw > 80:
            continue
        if cx + cw >= strip_w - 5:
            continue
        letter_boxes.append((cx, cy, cw, ch))

    if not letter_boxes:
        return None

    # Sort left-to-right and pick the first (leftmost) letter cluster (the grade badge)
    letter_boxes.sort(key=lambda b: b[0])
    gx1, gy1, gw, gh = letter_boxes[0]
    gx2 = gx1 + gw
    gy2 = gy1 + gh

    # Merge any immediately adjacent letter (e.g., "ABS") within 20px horizontally
    for cx, cy, cw, ch in letter_boxes[1:]:
        if cx - gx2 <= 20 and abs(cy - gy1) <= 15:
            gx2 = max(gx2, cx + cw)
            gy1 = min(gy1, cy)
            gy2 = max(gy2, cy + ch)

    pad = 10
    bx1 = max(0, gx1 - pad)
    bx2 = min(strip_w, gx2 + pad)
    by1 = max(0, gy1 - pad)
    by2 = min(strip_h, gy2 + pad)

    crop = strip[by1:by2, bx1:bx2]
    if crop.size == 0:
        return None

    # Add white border so the recognizer has clean margins
    crop_bgr = cv2.cvtColor(crop, cv2.COLOR_GRAY2BGR)
    crop_padded = cv2.copyMakeBorder(
        crop_bgr, 12, 12, 16, 16, cv2.BORDER_CONSTANT, value=(255, 255, 255)
    )

    rec_result = ocr_engine.ocr(crop_padded, det=False, rec=True, cls=False)
    if not rec_result or not rec_result[0]:
        return None

    text = str(rec_result[0][0][0]).strip().upper()
    return text or None
