import os
from typing import List, Optional
from urllib.error import HTTPError, URLError
from urllib.parse import urlparse
from urllib.request import Request, urlopen

from fastapi import FastAPI, File, Form, UploadFile
from fastapi.middleware.cors import CORSMiddleware

from parsers.budget_parser import detect_source_type, parse_budget_multisource
from parsers.checkin_parser import parse_checkin_text
from parsers.emissoes_vip_parser import (
    detect_travel_miles_source_type,
    parse_emissoes_vip_multisource,
)
from parsers.miles_quotes.diagnostics import build_extraction_debug
from parsers.layout_detector import detect_layout, source_type_from_layout
from parsers.hotel_do_parser import (
    detect_hotel_do_source_type,
    parse_hotel_do_multisource,
)
from parsers.iddas_html_parser import (
    IddasUrlError,
    parse_iddas_reservation_html,
    validate_iddas_url,
)
from parsers.promocoes_pontos_parser import (
    detect_promotion_points_source_type,
    parse_promocoes_pontos_text,
)
from schemas.budget import BudgetData
from schemas.checkin import CheckinData
from schemas.emissoes_vip import EmissoesVipData
from schemas.hotel_do import HotelDoData
from schemas.iddas import IddasBuscarPayload, IddasResult
from schemas.promocoes_pontos import PromocoesPontosData
from services.ocr_service import (
    empty_ocr_confidence_summary,
    extract_text_from_image,
    extract_text_with_confidence_from_image,
)
from services.pdf_service import extract_text_from_pdf
from services.regional_ocr_service import extract_regional_text_from_image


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


ALLOWED_VOAJET_HOSTS = {"voajet.com.br", "app.voajet.com.br", "www.voajet.com.br"}


def safe_voajet_endpoint():
    endpoint = os.getenv("VOAJET_TICKET_ENDPOINT", "https://app.voajet.com.br/")
    parsed = urlparse(endpoint)
    host = (parsed.hostname or "").lower()
    if parsed.scheme != "https" or host not in ALLOWED_VOAJET_HOSTS:
        raise ValueError("Endpoint Voajet inválido ou não permitido.")
    return endpoint


def fetch_iddas_reservation_page(url: str):
    request = Request(
        url,
        headers={
            "Accept": "text/html,application/xhtml+xml",
            "User-Agent": "MRL-Travel-IA/1.0",
        },
        method="GET",
    )
    with urlopen(request, timeout=20) as response:
        charset = response.headers.get_content_charset() or "utf-8"
        return {
            "html": response.read().decode(charset, errors="replace"),
            "status": response.status,
        }


def extract_text(file_bytes: bytes, content_type: str) -> str:
    if content_type == "application/pdf":
        return extract_text_from_pdf(file_bytes)

    if content_type.startswith("image/"):
        return extract_text_from_image(file_bytes)

    raise ValueError("Tipo de arquivo não suportado. Envie JPG, PNG, WEBP ou PDF.")


def extract_text_payload(
    file_bytes: bytes,
    content_type: str,
    collect_debug=False,
    filename="arquivo",
):
    if content_type == "application/pdf":
        text = extract_text_from_pdf(file_bytes)
        layout_info = detect_layout(text)
        return {
            "text": text,
            "ocr_confidence_summary": empty_ocr_confidence_summary(),
            "ocr_engine": {"source": "pdf_text_extraction"},
            "layout": layout_info.get("layout", "unknown"),
            "layout_score": layout_info.get("score", 0),
            "layout_signals": layout_info.get("signals", []),
            "regions": {},
            "region_debug": [],
            "regional_text": "",
        }

    if content_type.startswith("image/"):
        if collect_debug:
            payload = extract_text_with_confidence_from_image(file_bytes)
        else:
            payload = {
                "text": extract_text_from_image(file_bytes),
                "ocr_confidence_summary": empty_ocr_confidence_summary(),
                "ocr_engine": {"source": "image_ocr"},
            }

        regional_payload = extract_regional_text_from_image(
            file_bytes,
            full_text=payload.get("text", ""),
            filename=filename,
        )
        return {**payload, **regional_payload}

    raise ValueError("Tipo de arquivo nao suportado. Envie JPG, PNG, WEBP ou PDF.")


def combine_texts(raw_text: str, text: str, message: str) -> str:
    return "\n".join(part for part in [raw_text, text or "", message or ""] if part)


def first_text(*values: str) -> str:
    for value in values:
        if value and value.strip():
            return value.strip()

    return ""


def dedupe_uploads(*upload_groups):
    all_files = []

    for group in upload_groups:
        if not group:
            continue

        if isinstance(group, list):
            all_files.extend(group)
        else:
            all_files.append(group)

    deduped_files = []
    seen_files = set()

    for upload in all_files:
        key = (
            upload.filename or "",
            upload.content_type or "",
            getattr(upload, "size", None),
        )
        if key in seen_files:
            continue

        seen_files.add(key)
        deduped_files.append(upload)

    return deduped_files


def upload_source_type(content_type: str) -> str:
    if (content_type or "").startswith("image/"):
        return "ocr_image"

    if content_type == "application/pdf":
        return "pdf_text"

    return "uploaded_file"


def manual_text_item(raw_text: str):
    if not raw_text.strip():
        return None

    return {
        "filename": "texto_colado_usuario",
        "content_type": "text/plain",
        "raw_text": raw_text.strip(),
        "source_type": "manual_text",
    }


def display_text_item(item):
    source_type = item.get("source_type", "unknown")
    filename = item.get("filename", "texto")
    region_text = item.get("regional_text", "")
    region_section = f"\n\n{region_text}" if region_text else ""
    layout = item.get("layout", "")
    layout_label = f" | LAYOUT: {layout}" if layout else ""
    return (
        f"--- FILE: {filename} | SOURCE: {source_type}{layout_label} ---\n"
        f"{item.get('raw_text', '')}{region_section}"
    )


def combine_raw_text_items(raw_texts) -> str:
    return "\n\n".join(
        display_text_item(item)
        for item in raw_texts
        if item.get("raw_text", "").strip() or item.get("regional_text", "").strip()
    )


def add_manual_text(raw_texts, raw_text: str):
    item = manual_text_item(raw_text)

    if item:
        raw_texts.append(item)

    return raw_texts


def upload_text_item(upload, payload, parser_source_type=""):
    layout = payload.get("layout", "unknown")
    inferred_parser_source_type = parser_source_type or source_type_from_layout(layout)

    return {
        "filename": upload.filename or "arquivo",
        "content_type": upload.content_type or "",
        "raw_text": payload.get("text", ""),
        "source_type": upload_source_type(upload.content_type or ""),
        "parser_source_type": inferred_parser_source_type,
        "layout": layout,
        "layout_score": payload.get("layout_score", 0),
        "layout_signals": payload.get("layout_signals", []),
        "regions": payload.get("regions", {}),
        "region_debug": payload.get("region_debug", []),
        "regional_text": payload.get("regional_text", ""),
    }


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


@app.post("/iddas/buscar")
async def buscar_reserva_iddas(payload: IddasBuscarPayload):
    try:
        safe_url = validate_iddas_url(payload.url)
        fetched = fetch_iddas_reservation_page(safe_url)
        parsed = parse_iddas_reservation_html(
            fetched["html"],
            source_url=safe_url,
            company=payload.company,
            http_status=fetched["status"],
        )
        data = IddasResult(**parsed)
        data_dict = model_to_dict(data)
        has_reservation_data = bool(
            (data.reservation.passengers or data.reservation.mainPassengerName)
            and data.reservation.passengersCount >= 1
            and (data.reservation.flights or data.reservation.hotels)
        )

        if not has_reservation_data:
            return {
                "success": False,
                "error": "Nao foi possivel identificar dados suficientes na reserva IDDAS.",
                "data": data_dict,
            }

        warning = None
        if data.status == "partial":
            warning = "Reserva encontrada, mas alguns blocos nao puderam ser extraidos."

        return {
            "success": True,
            "warning": warning,
            "data": data_dict,
        }
    except IddasUrlError as error:
        return {"success": False, "error": str(error)}
    except TimeoutError:
        return {
            "success": False,
            "error": "O servidor demorou para responder. Tente novamente.",
        }
    except HTTPError as error:
        if error.code == 404:
            message = "Reserva IDDAS nao encontrada. Verifique o link informado."
        else:
            message = "Nao foi possivel acessar a reserva IDDAS."
        return {"success": False, "error": message}
    except URLError:
        return {
            "success": False,
            "error": "Nao foi possivel conectar ao IDDAS. Verifique sua conexao.",
        }
    except ValueError as error:
        return {"success": False, "error": str(error)}
    except Exception:
        return {
            "success": False,
            "error": "Nao foi possivel extrair a reserva IDDAS.",
        }


@app.post("/iddas/buscar-legacy")
async def buscar_bilhete_iddas_legacy(payload):
    supported_airlines = {"LATAM", "GOL", "Azul", "American Airlines", "American"}
    if payload.airline not in supported_airlines:
        return {
            "success": False,
            "error": "Companhia aérea não disponível para importação.",
        }

    try:
        raw_response = fetch_voajet_ticket_page(payload)
        parsed = parse_voajet_response(
            raw_response,
            airline=payload.airline,
            purchase_number=payload.purchaseNumber,
            last_name=payload.lastName,
        )
        data = IddasResult(**parsed)
        data_dict = model_to_dict(data)
        has_ticket_data = bool(
            data.localizador
            or data.passageiros
            or data.ida.origem
            or data.volta.origem
        )

        if not has_ticket_data:
            return {
                "success": False,
                "error": "Bilhete não encontrado. Verifique o número da compra e o sobrenome.",
                "data": data_dict,
            }

        warning = None
        if not data.localizador or not data.passageiros or not data.ida.origem:
            warning = "Bilhete encontrado, mas alguns dados não puderam ser extraídos."

        return {
            "success": True,
            "warning": warning,
            "data": data_dict,
        }
    except TimeoutError:
        return {
            "success": False,
            "error": "O servidor demorou para responder. Tente novamente.",
        }
    except HTTPError as error:
        if error.code == 404:
            message = "Bilhete não encontrado. Verifique o número da compra e o sobrenome."
        else:
            message = "Não foi possível conectar. Verifique sua conexão."
        return {"success": False, "error": message}
    except URLError:
        return {
            "success": False,
            "error": "Não foi possível conectar. Verifique sua conexão.",
        }
    except ValueError as error:
        return {"success": False, "error": str(error)}
    except Exception:
        return {
            "success": False,
            "error": "Não foi possível buscar o bilhete.",
        }

@app.post("/extract/budget")
async def extract_budget(
    files: Optional[List[UploadFile]] = File(None),
    file: Optional[UploadFile] = File(None),
    mode: str = Form("ORÇAMENTO"),
    message: str = Form(""),
    text: str = Form(""),
    raw_text_input: str = Form(""),
):
    try:
        deduped_files = dedupe_uploads(files, file)
        manual_text = first_text(raw_text_input, text, message)

        if not deduped_files and not manual_text:
            return {
                "success": False,
                "error": "Envie pelo menos um arquivo ou texto para extração.",
            }

        file_raw_texts = []

        for upload in deduped_files:
            file_bytes = await upload.read()
            if not file_bytes:
                continue

            extracted_payload = extract_text_payload(
                file_bytes,
                upload.content_type or "",
                filename=upload.filename or "arquivo",
            )
            parser_source_type = detect_source_type(
                "\n\n".join(
                    part
                    for part in [
                        extracted_payload.get("regional_text", ""),
                        extracted_payload.get("text", ""),
                    ]
                    if part
                )
            )
            file_raw_texts.append(
                upload_text_item(upload, extracted_payload, parser_source_type)
            )

        raw_texts = add_manual_text([*file_raw_texts], manual_text)
        raw_text_combined = combine_raw_text_items(raw_texts)
        parsed_budget = parse_budget_multisource(
            file_raw_texts,
            message=manual_text,
            mode=mode,
        )
        data = BudgetData(**parsed_budget)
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
            "debug": parsed_budget.get("_debug", {}),
        }
    except Exception as error:
        return {
            "success": False,
            "error": str(error),
        }


@app.post("/extract/checkin")
async def extract_checkin(
    files: Optional[List[UploadFile]] = File(None),
    file: Optional[UploadFile] = File(None),
    message: str = Form(""),
    text: str = Form(""),
    raw_text_input: str = Form(""),
):
    try:
        deduped_files = dedupe_uploads(files, file)
        manual_text = first_text(raw_text_input, text, message)

        if not deduped_files and not manual_text:
            return {
                "success": False,
                "error": "Envie pelo menos um arquivo ou texto para extração.",
            }

        file_raw_texts = []

        for upload in deduped_files:
            file_bytes = await upload.read()
            if not file_bytes:
                continue

            raw_text = extract_text(file_bytes, upload.content_type or "")
            file_raw_texts.append(
                {
                    "filename": upload.filename or "arquivo",
                    "content_type": upload.content_type or "",
                    "raw_text": raw_text,
                    "source_type": upload_source_type(upload.content_type or ""),
                }
            )

        raw_texts = add_manual_text([*file_raw_texts], manual_text)
        raw_text_combined = combine_raw_text_items(raw_texts)
        parsed_checkin = parse_checkin_text(raw_text_combined)
        data = CheckinData(**parsed_checkin)

        return {
            "success": True,
            "warning": None if raw_text_combined.strip() else "Nenhum texto foi identificado automaticamente.",
            "raw_text": raw_text_combined,
            "rawText": raw_text_combined,
            "raw_texts": raw_texts,
            "rawTexts": raw_texts,
            "data": model_to_dict(data),
            "debug": parsed_checkin.get("_debug", {}),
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
    raw_text_input: str = Form(""),
):
    try:
        deduped_files = dedupe_uploads(files, file)
        manual_text = first_text(raw_text_input, text, message)

        if not deduped_files and not manual_text:
            return {
                "success": False,
                "error": "Envie pelo menos um arquivo ou texto para extração.",
            }

        file_raw_texts = []

        for upload in deduped_files:
            file_bytes = await upload.read()
            if not file_bytes:
                continue

            extracted_payload = extract_text_payload(
                file_bytes,
                upload.content_type or "",
                filename=upload.filename or "arquivo",
            )
            parser_text = "\n\n".join(
                part
                for part in [
                    extracted_payload.get("regional_text", ""),
                    extracted_payload.get("text", ""),
                ]
                if part
            )
            source_type = detect_hotel_do_source_type(parser_text)
            item = upload_text_item(upload, extracted_payload, source_type)
            item["source_type"] = source_type
            item["content_source_type"] = upload_source_type(upload.content_type or "")
            file_raw_texts.append(item)

        raw_texts = add_manual_text([*file_raw_texts], manual_text)
        raw_text_combined = combine_raw_text_items(raw_texts)
        parsed = parse_hotel_do_multisource(raw_texts)
        data = HotelDoData(**parsed)

        return {
            "success": True,
            "warning": None if raw_text_combined.strip() else "Nenhum texto foi identificado automaticamente.",
            "raw_text": raw_text_combined,
            "rawText": raw_text_combined,
            "raw_texts": raw_texts,
            "rawTexts": raw_texts,
            "data": model_to_dict(data),
            "debug": parsed.get("_debug", {}),
        }
    except Exception as error:
        return {
            "success": False,
            "error": str(error),
        }


@app.post("/extract/emissoes-vip")
async def extract_emissoes_vip(
    files: Optional[List[UploadFile]] = File(None),
    file: Optional[UploadFile] = File(None),
    airline_mode: str = Form(""),
    mode: str = Form(""),
    message: str = Form(""),
    text: str = Form(""),
    raw_text_input: str = Form(""),
    debug: bool = Form(False),
):
    try:
        deduped_files = dedupe_uploads(files, file)
        manual_text = first_text(raw_text_input, text, message)

        if not deduped_files and not manual_text:
            return {
                "success": False,
                "error": "Envie pelo menos um arquivo ou texto para extração.",
            }

        file_raw_texts = []

        for upload in deduped_files:
            file_bytes = await upload.read()
            if not file_bytes:
                continue

            extracted_payload = extract_text_payload(
                file_bytes,
                upload.content_type or "",
                collect_debug=debug,
                filename=upload.filename or "arquivo",
            )
            raw_text = extracted_payload["text"]
            parser_text = "\n\n".join(
                part
                for part in [
                    extracted_payload.get("regional_text", ""),
                    raw_text,
                ]
                if part
            )
            parser_source_type = detect_travel_miles_source_type(parser_text)
            raw_text_item = upload_text_item(upload, extracted_payload, parser_source_type)

            if debug:
                raw_text_item["ocr_confidence_summary"] = extracted_payload.get(
                    "ocr_confidence_summary",
                    empty_ocr_confidence_summary(),
                )
                raw_text_item["ocr_engine"] = extracted_payload.get("ocr_engine", {})

            file_raw_texts.append(raw_text_item)

        raw_texts = add_manual_text([*file_raw_texts], manual_text)
        raw_text_combined = combine_raw_text_items(raw_texts)
        parsed = parse_emissoes_vip_multisource(
            file_raw_texts,
            message=manual_text,
            airline_mode=airline_mode or mode,
        )
        data = EmissoesVipData(**parsed)
        warning = None

        if not raw_text_combined.strip():
            warning = "Nenhum texto foi identificado automaticamente. Revise e preencha os campos manualmente."

        result = {
            "success": True,
            "warning": warning,
            "raw_text": raw_text_combined,
            "rawText": raw_text_combined,
            "raw_texts": raw_texts,
            "rawTexts": raw_texts,
            "data": model_to_dict(data),
        }

        if debug:
            result["debug"] = build_extraction_debug(
                raw_text_combined,
                parsed,
                raw_texts=raw_texts,
                base_debug=parsed.get("_debug", {}),
                airline_mode=airline_mode or mode,
            )

        return result
    except Exception as error:
        return {
            "success": False,
            "error": str(error),
        }


@app.post("/extract/promocoes-pontos")
async def extract_promocoes_pontos(
    files: Optional[List[UploadFile]] = File(None),
    file: Optional[UploadFile] = File(None),
    message: str = Form(""),
    text: str = Form(""),
    raw_text_input: str = Form(""),
    link: str = Form(""),
):
    try:
        deduped_files = dedupe_uploads(files, file)
        manual_text = first_text(raw_text_input, text, message)

        if not deduped_files and not manual_text:
            return {
                "success": False,
                "error": "Envie pelo menos um arquivo ou texto para extração.",
            }

        file_raw_texts = []

        for upload in deduped_files:
            file_bytes = await upload.read()
            if not file_bytes:
                continue

            raw_text = extract_text(file_bytes, upload.content_type or "")
            parser_source_type = detect_promotion_points_source_type(raw_text)
            file_raw_texts.append(
                {
                    "filename": upload.filename or "arquivo",
                    "content_type": upload.content_type or "",
                    "raw_text": raw_text,
                    "source_type": upload_source_type(upload.content_type or ""),
                    "parser_source_type": parser_source_type,
                }
            )

        raw_texts = add_manual_text([*file_raw_texts], manual_text)
        raw_text_combined = combine_raw_text_items(raw_texts)
        parsed = parse_promocoes_pontos_text(
            raw_text_combined,
            message="",
            link=link,
        )
        data = PromocoesPontosData(**parsed)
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
            "debug": parsed.get("_debug", {}),
        }
    except Exception as error:
        return {
            "success": False,
            "error": str(error),
        }
