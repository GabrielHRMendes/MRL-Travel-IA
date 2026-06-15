from io import BytesIO
import os
import shutil

import cv2
import numpy as np
import pytesseract
from PIL import Image, ImageEnhance


LOW_CONFIDENCE_THRESHOLD = 65


def configure_tesseract() -> str:
    possible_paths = [
        r"C:\Program Files\Tesseract-OCR\tesseract.exe",
        r"C:\Program Files (x86)\Tesseract-OCR\tesseract.exe",
    ]

    detected = shutil.which("tesseract")

    if detected:
        pytesseract.pytesseract.tesseract_cmd = detected
        return detected

    for path in possible_paths:
        if os.path.exists(path):
            pytesseract.pytesseract.tesseract_cmd = path
            return path

    raise RuntimeError(
        "Tesseract nao encontrado. Instale o Tesseract OCR ou configure o caminho em ocr_service.py."
    )


def get_available_lang() -> str:
    try:
        langs = pytesseract.get_languages(config="")

        if "por" in langs and "eng" in langs:
            return "por+eng"

        if "por" in langs:
            return "por"

        if "eng" in langs:
            return "eng"
    except Exception as error:
        print("Erro ao listar idiomas do Tesseract:", error)

    return "eng"


def parse_confidence(value) -> float | None:
    try:
        confidence = float(value)
    except (TypeError, ValueError):
        return None

    return confidence if confidence >= 0 else None


def summarize_ocr_data(data, low_confidence_threshold=LOW_CONFIDENCE_THRESHOLD):
    tokens = []
    confidences = []

    for index, text in enumerate(data.get("text", [])):
        token_text = (text or "").strip()
        confidence = parse_confidence(data.get("conf", [None])[index])

        if not token_text or confidence is None:
            continue

        token = {
            "text": token_text,
            "confidence": round(confidence, 2),
            "left": int(data.get("left", [0])[index] or 0),
            "top": int(data.get("top", [0])[index] or 0),
            "width": int(data.get("width", [0])[index] or 0),
            "height": int(data.get("height", [0])[index] or 0),
            "page_num": int(data.get("page_num", [0])[index] or 0),
            "block_num": int(data.get("block_num", [0])[index] or 0),
            "line_num": int(data.get("line_num", [0])[index] or 0),
            "word_num": int(data.get("word_num", [0])[index] or 0),
        }
        tokens.append(token)
        confidences.append(confidence)

    mean = round(sum(confidences) / len(confidences), 2) if confidences else None
    low_confidence_tokens = [
        token for token in tokens if token["confidence"] < low_confidence_threshold
    ]

    return {
        "mean": mean,
        "low_confidence_threshold": low_confidence_threshold,
        "low_confidence_tokens": low_confidence_tokens,
        "tokens": tokens,
    }


def empty_ocr_confidence_summary():
    return {
        "mean": None,
        "low_confidence_threshold": LOW_CONFIDENCE_THRESHOLD,
        "low_confidence_tokens": [],
        "tokens": [],
    }


def run_ocr(image, lang: str):
    configs = [
        "--oem 3 --psm 6",
        "--oem 3 --psm 11",
        "--oem 3 --psm 4",
        "--oem 3 --psm 3",
    ]

    best_text = ""
    best_config = configs[0]

    for config in configs:
        try:
            text = pytesseract.image_to_string(image, lang=lang, config=config) or ""

            if len(text.strip()) > len(best_text.strip()):
                best_text = text
                best_config = config

        except Exception as error:
            print(f"Erro no OCR com config {config}: {error}")

    return best_text, best_config


def prepare_image_variants(file_bytes: bytes):
    if not file_bytes:
        raise ValueError("Arquivo vazio recebido para OCR.")

    image = Image.open(BytesIO(file_bytes)).convert("RGB")

    os.makedirs("debug_uploads", exist_ok=True)
    image.save("debug_uploads/last_original.png")

    image = ImageEnhance.Contrast(image).enhance(1.4)
    open_cv_image = np.array(image)

    gray = cv2.cvtColor(open_cv_image, cv2.COLOR_RGB2GRAY)

    scaled = cv2.resize(
        gray,
        None,
        fx=2,
        fy=2,
        interpolation=cv2.INTER_CUBIC,
    )

    contrast = cv2.convertScaleAbs(scaled, alpha=1.5, beta=15)

    thresh = cv2.adaptiveThreshold(
        scaled,
        255,
        cv2.ADAPTIVE_THRESH_GAUSSIAN_C,
        cv2.THRESH_BINARY,
        31,
        11,
    )

    _, otsu = cv2.threshold(
        scaled,
        0,
        255,
        cv2.THRESH_BINARY + cv2.THRESH_OTSU,
    )

    cv2.imwrite("debug_uploads/last_processed.png", contrast)

    return [
        {"name": "scaled", "image": scaled},
        {"name": "contrast", "image": contrast},
        {"name": "adaptive_threshold", "image": thresh},
        {"name": "otsu", "image": otsu},
    ]


def collect_ocr_confidence(image, lang: str, config: str):
    try:
        data = pytesseract.image_to_data(
            image,
            lang=lang,
            config=config,
            output_type=pytesseract.Output.DICT,
        )
        return summarize_ocr_data(data)
    except Exception as error:
        print(f"Erro ao coletar confianca OCR com image_to_data: {error}")
        return empty_ocr_confidence_summary()


def run_image_ocr(file_bytes: bytes, collect_confidence=False):
    tesseract_path = configure_tesseract()

    print("Tesseract usado:", tesseract_path)

    lang = get_available_lang()

    print("Idioma OCR usado:", lang)

    candidates = []
    for variant in prepare_image_variants(file_bytes):
        text, config = run_ocr(variant["image"], lang)
        candidates.append(
            {
                "text": text,
                "config": config,
                "variant": variant["name"],
                "image": variant["image"],
            }
        )

    best_candidate = max(candidates, key=lambda value: len(value["text"].strip()))
    best_text = best_candidate["text"]
    confidence_summary = (
        collect_ocr_confidence(
            best_candidate["image"],
            lang,
            best_candidate["config"],
        )
        if collect_confidence
        else empty_ocr_confidence_summary()
    )

    print("Texto OCR tamanho:", len(best_text.strip()))
    print("Texto OCR previa:", best_text[:500])

    return {
        "text": best_text or "",
        "ocr_confidence_summary": confidence_summary,
        "ocr_engine": {
            "tesseract_path": tesseract_path,
            "lang": lang,
            "config": best_candidate["config"],
            "image_variant": best_candidate["variant"],
        },
    }


def extract_text_with_confidence_from_image(file_bytes: bytes):
    return run_image_ocr(file_bytes, collect_confidence=True)


def extract_text_from_image(file_bytes: bytes) -> str:
    return run_image_ocr(file_bytes, collect_confidence=False)["text"]
