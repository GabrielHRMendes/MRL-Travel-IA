import re

from .normalizers import compare_text, extract_dates_pt_br, normalize_ocr_text, normalized_lines
from .ocr_tokens import normalize_ocr_tokens
from .semantic_dom import SemanticBlock, SemanticLayoutDom


PROGRAMS = [
    "Livelo",
    "Esfera",
    "Smiles",
    "Azul Fidelidade",
    "Latam Pass",
    "TudoAzul",
]

PARTNERS = [
    "Casas Bahia",
    "Sephora",
    "Natura",
    "Magazine Luiza",
    "Magalu",
    "Amazon",
    "Samsung",
    "Netshoes",
    "Centauro",
    "Renner",
    "Shopee",
    "Mercado Livre",
    "Carrefour",
]


def find_known_name(text, names):
    normalized = compare_text(text)
    for name in names:
        if compare_text(name) in normalized:
            return "Azul Fidelidade" if name == "TudoAzul" else ("Magazine Luiza" if name == "Magalu" else name)
    return ""


def point_lines(lines):
    return [
        line
        for line in lines
        if re.search(r"\b\d{1,3}(?:[,.]\d+)?\s*(?:pontos?|pts?)\b", compare_text(line))
        or re.search(r"\b\d{1,3}\s*(?:x|vezes)\b", compare_text(line))
    ]


def coupon_from_text(text):
    match = re.search(r"\bcupom\s+([A-Z0-9]{3,20})\b", text or "", re.I)
    if match and match.group(1).upper() not in {"NO", "SIM", "CUPOM", "OBRIGATORIO"}:
        return match.group(1).upper(), match.group(0)
    return "", ""


def build_points_promotion_semantic_dom(raw_text, tokens=None, regions=None):
    tokens = normalize_ocr_tokens(tokens)
    text = raw_text or "\n".join(str(value or "") for value in (regions or {}).values())
    normalized_text = normalize_ocr_text(text)
    lines = normalized_lines(normalized_text)
    blocks = []

    headline_text = "\n".join(lines[:8])
    program = find_known_name(headline_text + "\n" + normalized_text, PROGRAMS)
    partner = find_known_name(headline_text, PARTNERS) or find_known_name(normalized_text, PARTNERS)
    if headline_text or program or partner:
        blocks.append(
            SemanticBlock(
                role="headline_block",
                text=headline_text,
                fields={"program": program, "partner": partner},
                evidence={"program": program, "partner": partner},
                confidence=0.78 if program or partner else 0.55,
                tokens=tokens,
            )
        )

    offers = point_lines(lines)
    if offers:
        blocks.append(
            SemanticBlock(
                role="points_offer_block",
                text="\n".join(offers),
                fields={
                    "mainOffer": offers[0],
                    "secondaryOffers": offers[1:],
                },
                evidence={"offerLines": offers},
                confidence=0.84,
            )
        )

    coupon, coupon_evidence = coupon_from_text(normalized_text)
    coupon_lines = [line for line in lines if "cupom" in compare_text(line)]
    if coupon or coupon_lines:
        blocks.append(
            SemanticBlock(
                role="coupon_block",
                text="\n".join(coupon_lines),
                fields={
                    "couponRequired": bool(coupon or coupon_lines),
                    "coupon": coupon,
                },
                evidence={"coupon": coupon_evidence},
                confidence=0.82 if coupon else 0.68,
            )
        )

    dates = extract_dates_pt_br(normalized_text)
    validity_lines = [
        line
        for line in lines
        if any(keyword in compare_text(line) for keyword in ["valida", "validade", "ate", "periodo", "campanha"])
    ]
    if dates or validity_lines:
        blocks.append(
            SemanticBlock(
                role="validity_block",
                text="\n".join(validity_lines),
                fields={
                    "startDate": dates[0] if len(dates) >= 2 else "",
                    "endDate": dates[-1] if dates else "",
                    "dates": dates,
                },
                evidence={"dates": dates},
                confidence=0.78,
            )
        )

    rule_lines = [
        line
        for line in lines
        if any(keyword in compare_text(line) for keyword in ["regulamento", "credito", "prazo", "carrinho", "vendidos", "entregues"])
    ]
    if rule_lines:
        blocks.append(
            SemanticBlock(
                role="rules_block",
                text="\n".join(rule_lines),
                fields={"rules": rule_lines},
                confidence=0.7,
            )
        )

    return SemanticLayoutDom(
        source_type="promotion_points",
        blocks=blocks,
        enabled=bool(blocks),
        raw_text=text,
        normalized_text=normalized_text,
        confidence={block.role: block.confidence for block in blocks},
    )
