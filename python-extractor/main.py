from typing import List, Optional

from fastapi import FastAPI, File, Form, UploadFile
from fastapi.middleware.cors import CORSMiddleware

from parsers.budget_parser import detect_source_type, parse_budget_multisource
from parsers.checkin_parser import parse_checkin_text
from parsers.hotel_do_parser import parse_hotel_do_text
from schemas.budget import BudgetData
from schemas.checkin import CheckinData
from schemas.hotel_do import HotelDoData
from services.ocr_service import extract_text_from_image
from services.pdf_service import extract_text_from_pdf


app = FastAPI(title="MRL Travel Extractor")

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:3000",
        "http://127.0.0.1:3000",
        "http://localhost:3001",
        "http://127.0.0.1:3001",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


def model_to_dict(model):
    if hasattr(model, "model_dump"):
        return model.model_dump()

    return model.dict()


def extract_text(file_bytes: bytes, content_type: str) -> str:
    if content_type == "application/pdf":
        return extract_text_from_pdf(file_bytes)

    if content_type.startswith("image/"):
        return extract_text_from_image(file_bytes)

    raise ValueError("Tipo de arquivo não suportado. Envie JPG, PNG, WEBP ou PDF.")


def combine_texts(raw_text: str, text: str, message: str) -> str:
    return "\n".join(part for part in [raw_text, text or "", message or ""] if part)


@app.get("/health")
def health():
    return {"status": "ok"}


@app.get("/debug/tesseract")
def debug_tesseract():
    import os
    import shutil
    import pytesseract

    possible_paths = [
        r"C:\Program Files\Tesseract-OCR\tesseract.exe",
        r"C:\Program Files (x86)\Tesseract-OCR\tesseract.exe",
    ]

    detected = shutil.which("tesseract")
    existing_paths = [path for path in possible_paths if os.path.exists(path)]

    return {
        "shutil_which": detected,
        "configured_cmd": pytesseract.pytesseract.tesseract_cmd,
        "existing_paths": existing_paths
    }

@app.post("/extract/budget")
async def extract_budget(
    files: Optional[List[UploadFile]] = File(None),
    file: Optional[UploadFile] = File(None),
    mode: str = Form("ORÇAMENTO"),
    message: str = Form(""),
):
    try:
        all_files = []

        if files:
            all_files.extend(files)

        if file is not None:
            all_files.append(file)

        deduped_files = []
        seen_files = set()

        for upload in all_files:
            key = (upload.filename or "", upload.content_type or "")
            if key in seen_files:
                continue

            seen_files.add(key)
            deduped_files.append(upload)

        if not deduped_files and not message.strip():
            return {
                "success": False,
                "error": "Envie pelo menos um arquivo ou texto para extração.",
            }

        raw_texts = []

        for upload in deduped_files:
            file_bytes = await upload.read()
            if not file_bytes:
                continue

            raw_text = extract_text(file_bytes, upload.content_type or "")
            source_type = detect_source_type(raw_text)
            raw_texts.append(
                {
                    "filename": upload.filename or "arquivo",
                    "content_type": upload.content_type or "",
                    "raw_text": raw_text,
                    "source_type": source_type,
                }
            )

        combined_parts = [
            f"--- FILE: {item['filename']} | SOURCE: {item['source_type']} ---\n{item['raw_text']}"
            for item in raw_texts
        ]

        if message.strip():
            combined_parts.append(f"--- MANUAL MESSAGE ---\n{message}")

        raw_text_combined = "\n\n".join(combined_parts)
        data = BudgetData(
            **parse_budget_multisource(raw_texts, message=message, mode=mode)
        )
        warning = None

        if not raw_text_combined.strip():
            warning = "Nenhum texto foi identificado automaticamente. Revise e preencha os campos manualmente."

        return {
            "success": True,
            "warning": warning,
            "raw_text": raw_text_combined,
            "rawText": raw_text_combined,
            "raw_texts": raw_texts,
            "rawTexts": raw_texts,
            "data": model_to_dict(data),
        }
    except Exception as error:
        return {
            "success": False,
            "error": str(error),
        }


@app.post("/extract/checkin")
async def extract_checkin(
    file: UploadFile = File(...),
    message: str = Form(""),
):
    try:
        file_bytes = await file.read()
        raw_text = extract_text(file_bytes, file.content_type or "")
        full_text = f"{raw_text}\n{message or ''}"
        data = CheckinData(**parse_checkin_text(full_text))

        return {
            "success": True,
            "raw_text": raw_text,
            "data": model_to_dict(data),
        }
    except Exception as error:
        return {
            "success": False,
            "error": str(error),
        }


@app.post("/extract/hotel-do")
async def extract_hotel_do(
    files: Optional[List[UploadFile]] = File(None),
    file: UploadFile | None = File(None),
    text: str = Form(""),
    message: str = Form(""),
):
    try:
        all_files = []

        if files:
            all_files.extend(files)

        if file is not None:
            all_files.append(file)

        deduped_files = []
        seen_files = set()

        for upload in all_files:
            key = (upload.filename or "", upload.content_type or "")
            if key in seen_files:
                continue

            seen_files.add(key)
            deduped_files.append(upload)

        raw_texts = []

        for upload in deduped_files:
            file_bytes = await upload.read()
            if not file_bytes:
                continue

            raw_text = extract_text(file_bytes, upload.content_type or "")
            source_type = detect_source_type(raw_text)
            raw_texts.append(
                {
                    "filename": upload.filename or "arquivo",
                    "content_type": upload.content_type or "",
                    "raw_text": raw_text,
                    "source_type": source_type,
                }
            )

        combined_parts = [
            f"--- FILE: {item['filename']} | SOURCE: {item['source_type']} ---\n{item['raw_text']}"
            for item in raw_texts
        ]

        if text.strip():
            combined_parts.append(f"--- MANUAL TEXT ---\n{text}")

        if message.strip() and message.strip() != text.strip():
            combined_parts.append(f"--- MANUAL MESSAGE ---\n{message}")

        raw_text_combined = "\n\n".join(combined_parts)
        full_text = combine_texts(raw_text_combined, "", "")
        data = HotelDoData(**parse_hotel_do_text(full_text))

        return {
            "success": True,
            "warning": None if full_text.strip() else "Nenhum texto foi identificado automaticamente.",
            "raw_text": raw_text_combined,
            "rawText": raw_text_combined,
            "raw_texts": raw_texts,
            "rawTexts": raw_texts,
            "data": model_to_dict(data),
        }
    except Exception as error:
        return {
            "success": False,
            "error": str(error),
        }
