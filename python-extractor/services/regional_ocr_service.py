from io import BytesIO
import os
from pathlib import Path

import cv2
import numpy as np
import pytesseract
from PIL import Image, ImageEnhance

from parsers.layout_detector import detect_layout
from services.ocr_service import (
    configure_tesseract,
    get_available_lang,
    summarize_ocr_data,
    empty_ocr_confidence_summary,
)


REGION_SPECS = {
    "azul_miles": [
        ("financial_summary_top_right", (0.56, 0.00, 1.00, 0.24), "financial"),
        ("outbound_flight_block", (0.06, 0.24, 0.96, 0.58), "flight"),
        ("return_flight_block", (0.06, 0.56, 0.96, 0.90), "flight"),
    ],
    "latam_miles": [
        ("top_search_header", (0.00, 0.00, 1.00, 0.22), "text"),
        ("outbound_card", (0.04, 0.20, 0.96, 0.50), "flight"),
        ("return_card", (0.04, 0.47, 0.96, 0.76), "flight"),
        ("footer_total_summary", (0.04, 0.74, 1.00, 1.00), "financial"),
    ],
    "smiles_gol_miles": [
        ("outbound_flight_block", (0.00, 0.00, 1.00, 0.38), "flight"),
        ("return_flight_block_if_present", (0.00, 0.34, 1.00, 0.66), "flight"),
        ("taxes_block", (0.00, 0.60, 1.00, 0.82), "financial"),
        ("order_summary_block", (0.00, 0.78, 1.00, 1.00), "financial"),
    ],
    "azul_viagens_budget": [
        ("package_details_region", (0.00, 0.00, 1.00, 0.70), "text"),
        ("financial_summary_region", (0.00, 0.60, 1.00, 0.92), "financial"),
        ("promo_summary_region", (0.00, 0.82, 1.00, 1.00), "financial"),
    ],
    "hotel_do": [
        ("lodging_region", (0.00, 0.00, 1.00, 0.55), "text"),
        ("transfer_region", (0.00, 0.35, 1.00, 0.80), "text"),
        ("value_region", (0.00, 0.70, 1.00, 1.00), "financial"),
        ("flight_region", (0.00, 0.00, 1.00, 1.00), "flight"),
    ],
}

TESSERACT_CONFIG_BY_KIND = {
    "financial": "--oem 3 --psm 6 -c preserve_interword_spaces=1",
    "flight": "--oem 3 --psm 6 -c preserve_interword_spaces=1",
    "text": "--oem 3 --psm 6",
}


def crop_relative(image, box):
    width, height = image.size
    left, top, right, bottom = box
    return image.crop(
        (
            int(left * width),
            int(top * height),
            int(right * width),
            int(bottom * height),
        )
    )


def preprocess_region(region):
    region = region.convert("RGB")
    region = ImageEnhance.Contrast(region).enhance(1.5)
    open_cv_image = np.array(region)
    gray = cv2.cvtColor(open_cv_image, cv2.COLOR_RGB2GRAY)
    scaled = cv2.resize(gray, None, fx=1.8, fy=1.8, interpolation=cv2.INTER_CUBIC)
    return cv2.convertScaleAbs(scaled, alpha=1.35, beta=12)


def should_save_debug():
    return os.getenv("ENVIRONMENT", "").lower() in {"dev", "development", "local"} or os.getenv(
        "DEBUG_REGIONAL_OCR", ""
    ).lower() in {"1", "true", "yes"}


def save_debug_region(image, layout, name, filename="region"):
    if not should_save_debug():
        return ""

    output_dir = Path("debug_uploads") / "regions" / (layout or "unknown")
    output_dir.mkdir(parents=True, exist_ok=True)
    safe_filename = "".join(char if char.isalnum() else "_" for char in filename)[:50]
    path = output_dir / f"{safe_filename}_{name}.png"
    cv2.imwrite(str(path), image)
    return str(path)


def ocr_region(image, lang, kind):
    config = TESSERACT_CONFIG_BY_KIND.get(kind, TESSERACT_CONFIG_BY_KIND["text"])
    text = pytesseract.image_to_string(image, lang=lang, config=config) or ""
    try:
        data = pytesseract.image_to_data(
            image,
            lang=lang,
            config=config,
            output_type=pytesseract.Output.DICT,
        )
        confidence = summarize_ocr_data(data)
    except Exception:
        confidence = empty_ocr_confidence_summary()

    return text.strip(), confidence, config


def extract_regional_text_from_image(file_bytes, full_text="", filename="arquivo"):
    configure_tesseract()
    lang = get_available_lang()
    layout_info = detect_layout(full_text or "")
    layout = layout_info["layout"]
    specs = REGION_SPECS.get(layout, [])

    if not specs:
        return {
            "layout": layout,
            "layout_score": layout_info.get("score", 0),
            "layout_signals": layout_info.get("signals", []),
            "regions": {},
            "region_debug": [],
            "regional_text": "",
        }

    image = Image.open(BytesIO(file_bytes)).convert("RGB")
    regions = {}
    region_debug = []

    for name, box, kind in specs:
        cropped = crop_relative(image, box)
        processed = preprocess_region(cropped)
        text, confidence, config = ocr_region(processed, lang, kind)
        debug_path = save_debug_region(processed, layout, name, filename=filename)
        regions[name] = text
        region_debug.append(
            {
                "name": name,
                "kind": kind,
                "box": box,
                "config": config,
                "confidence": confidence.get("mean"),
                "chars": len(text),
                "debug_path": debug_path,
            }
        )

    regional_text = "\n\n".join(
        f"--- REGION: {name} ---\n{text}"
        for name, text in regions.items()
        if text
    )

    return {
        "layout": layout,
        "layout_score": layout_info.get("score", 0),
        "layout_signals": layout_info.get("signals", []),
        "regions": regions,
        "region_debug": region_debug,
        "regional_text": regional_text,
    }
