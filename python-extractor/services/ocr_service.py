from io import BytesIO
import os
import shutil

import cv2
import numpy as np
import pytesseract
from PIL import Image, ImageEnhance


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
        "Tesseract não encontrado. Instale o Tesseract OCR ou configure o caminho em ocr_service.py."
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


def run_ocr(image, lang: str) -> str:
    configs = [
        "--oem 3 --psm 6",
        "--oem 3 --psm 11",
        "--oem 3 --psm 4",
        "--oem 3 --psm 3",
    ]

    best_text = ""

    for config in configs:
        try:
            text = pytesseract.image_to_string(image, lang=lang, config=config) or ""

            if len(text.strip()) > len(best_text.strip()):
                best_text = text

        except Exception as error:
            print(f"Erro no OCR com config {config}: {error}")

    return best_text


def extract_text_from_image(file_bytes: bytes) -> str:
    tesseract_path = configure_tesseract()

    print("Tesseract usado:", tesseract_path)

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

    lang = get_available_lang()

    print("Idioma OCR usado:", lang)

    candidates = [
        run_ocr(scaled, lang),
        run_ocr(contrast, lang),
        run_ocr(thresh, lang),
        run_ocr(otsu, lang),
    ]

    best_text = max(candidates, key=lambda value: len(value.strip()))

    print("Texto OCR tamanho:", len(best_text.strip()))
    print("Texto OCR prévia:", best_text[:500])

    return best_text or ""