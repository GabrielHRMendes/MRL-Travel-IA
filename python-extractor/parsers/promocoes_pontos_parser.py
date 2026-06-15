import re

from parsers.layout.points_promotion_semantic_builder import build_points_promotion_semantic_dom
from utils.text import normalize_spaces, normalize_text, strip_accents


PROGRAMS = [
    "Livelo",
    "Esfera",
    "Smiles",
    "Azul Fidelidade",
    "Latam Pass",
    "TudoAzul",
]

KNOWN_PARTNERS = [
    "Casas Bahia",
    "Sephora",
    "Natura",
    "Magazine Luiza",
    "Magalu",
    "Amazon",
    "Samsung",
    "Ponto",
    "Netshoes",
    "Centauro",
    "MadeiraMadeira",
    "Renner",
    "Riachuelo",
    "Shopee",
    "Mercado Livre",
    "Extra",
    "Carrefour",
    "Fast Shop",
    "Compra Certa",
]

INVALID_COUPON_CODES = {"NO", "SIM", "TRUE", "FALSE", "CUPOM", "OBRIGATORIO"}
PARTNER_STOP_WORDS = {
    "home",
    "juntar pontos",
    "regra",
    "prazo",
    "consulte",
    "regulamento",
    "campanha",
    "promocao",
}


def empty_promotion_points():
    return {
        "programa": "",
        "parceiro": "",
        "pontuacao_maxima": "",
        "pontuacao_principal": "",
        "usar_ate": True,
        "regras_pontuacao": [],
        "pontuacao_secundaria": [],
        "cupom_obrigatorio": False,
        "cupom": "",
        "validade_tipo": "",
        "data_inicio": "",
        "data_fim": "",
        "data_limite": "",
        "prazo_credito": "",
        "observacoes": [],
        "link": "",
        "pontuacao_clube": "",
        "nome_clube": "",
        "pontuacao_demais_clientes": "",
        "pontuacao_categoria_especifica": "",
        "categoria_especifica": "",
        "valido_vendidos_entregues_parceiro": False,
        "formas_pagamento": "",
        "esvaziar_carrinho": True,
        "gravar_processo": True,
        "conferir_regulamento": True,
        "observacoes_extras": "",
        "template_mode": "simple",
    }


def normalize_for_compare(value):
    value = strip_accents(value or "").lower()
    value = re.sub(r"[^a-z0-9]+", " ", value)
    return normalize_spaces(value)


def clean_text_for_parser(text):
    return normalize_text(text or "")


def detect_promotion_points_source_type(_text):
    return "promotion_points_campaign"


def extract_link(text, manual_link=""):
    if manual_link.strip():
        return manual_link.strip()

    match = re.search(r"https?://[^\s)>\]]+", text or "", re.I)
    return match.group(0).rstrip(".,;") if match else ""


def find_known_name(text, names):
    normalized = normalize_for_compare(text)

    for name in names:
        normalized_name = normalize_for_compare(name)
        pattern = rf"(?<![a-z0-9]){re.escape(normalized_name)}(?![a-z0-9])"
        if re.search(pattern, normalized):
            return name

    return ""


def extract_program(text):
    program, _matched_text, _strategy = extract_program_details(text)
    return program


def extract_program_details(text):
    program = find_known_name(text, PROGRAMS)
    if program == "TudoAzul":
        program = "Azul Fidelidade"

    matched_text = ""
    if program:
        match = re.search(re.escape(program), text or "", re.I)
        matched_text = match.group(0) if match else program

    return program, matched_text, "Logotipo/transcricao ou texto caracteristico do programa"


def extract_partner(text, program=""):
    partner, _matched_text, _strategy = extract_partner_details(text, program)
    return partner


def extract_partner_details(text, program=""):
    breadcrumb_match = re.search(
        r"Home\s*>\s*Juntar\s+Pontos\s*>\s*([^\n>|]+)",
        text or "",
        re.I,
    )
    if breadcrumb_match:
        candidate = normalize_spaces(breadcrumb_match.group(1).strip(" -:|"))
        if candidate and not (
            program and normalize_for_compare(candidate) == normalize_for_compare(program)
        ):
            return (
                candidate,
                normalize_spaces(breadcrumb_match.group(0)),
                f"Breadcrumb Home > Juntar Pontos > {candidate}",
            )

    highlighted_partner = extract_highlighted_partner_near_offer(text, program)
    if highlighted_partner:
        return highlighted_partner

    partner = find_known_name(text, KNOWN_PARTNERS)
    if partner == "Magalu":
        partner = "Magazine Luiza"
    if partner:
        match = re.search(re.escape(partner), text or "", re.I)
        return (
            partner,
            match.group(0) if match else partner,
            "Nome conhecido localizado no OCR",
        )

    headline = " ".join((text or "").splitlines()[:6])
    match = re.search(
        r"(?:&|\+|com|no|na)\s+([A-ZÀ-Ú][A-Za-zÀ-ÿ0-9 .'-]{2,40})",
        headline,
        re.I,
    )

    if match:
        candidate = normalize_spaces(match.group(1).strip(" -:|"))
        if program and normalize_for_compare(candidate) == normalize_for_compare(program):
            return "", "", "Candidato igual ao programa descartado"
        return candidate, normalize_spaces(match.group(0)), "Titulo ou chamada da campanha"

    return "", "", "Parceiro nao identificado com seguranca"


def canonical_partner_name(value):
    normalized_value = normalize_for_compare(value)

    for partner in KNOWN_PARTNERS:
        if normalize_for_compare(partner) == normalized_value:
            return "Magazine Luiza" if partner == "Magalu" else partner

    return title_from_match(value)


def is_partner_candidate(value, program=""):
    candidate = normalize_spaces(value or "").strip(" -:|")
    normalized = normalize_for_compare(candidate)

    if not candidate or len(candidate) < 3 or len(candidate) > 45:
        return False
    if program and normalized == normalize_for_compare(program):
        return False
    if normalized in {normalize_for_compare(item) for item in PROGRAMS}:
        return False
    if normalized in PARTNER_STOP_WORDS:
        return False
    if re.search(r"\b(?:pontos?|pts?|cupom|valid[ao]|ganhe|campanha)\b", normalized):
        return False
    if re.search(r"\d", candidate):
        return False

    return bool(re.search(r"[A-Za-zÀ-ÿ]", candidate))


def nearby_offer_lines(text):
    lines = [normalize_spaces(line) for line in (text or "").splitlines()]
    lines = [line for line in lines if line]
    point_index = next(
        (index for index, line in enumerate(lines) if point_matches(line)),
        -1,
    )

    if point_index < 0:
        return lines[:8]

    start = max(0, point_index - 5)
    end = min(len(lines), point_index + 3)
    return lines[start:end]


def extract_highlighted_partner_near_offer(text, program=""):
    lines = nearby_offer_lines(text)

    for line in lines:
        for partner in KNOWN_PARTNERS:
            pattern = rf"(?<![A-Za-z0-9]){re.escape(partner)}(?![A-Za-z0-9])"
            match = re.search(pattern, line, re.I)
            if match and is_partner_candidate(partner, program):
                return (
                    canonical_partner_name(partner),
                    match.group(0),
                    "Nome de parceiro reconhecido próximo ao bloco principal da oferta.",
                )

    for line in lines:
        candidate = normalize_spaces(line.strip(" -:|"))
        if not is_partner_candidate(candidate, program):
            continue

        has_highlight_shape = (
            candidate.isupper()
            or re.match(r"^[A-ZÀ-Ý][A-Za-zÀ-ÿ]+(?:\s+[A-ZÀ-Ý][A-Za-zÀ-ÿ]+){0,2}$", candidate)
        )
        if has_highlight_shape:
            return (
                canonical_partner_name(candidate),
                candidate,
                "Nome isolado em destaque próximo ao bloco principal da oferta.",
            )

    return None


def format_points(value):
    value = normalize_spaces(value or "")
    if not value:
        return ""
    match = re.search(r"\d{1,3}(?:[,.]\d+)?", value)
    if not match:
        return value
    return match.group(0).replace(".", ",")


def point_matches(text):
    pattern = re.compile(
        r"(?P<ate>at[eé]\s+)?(?P<number>\d{1,3}(?:,\d+)?)\s*(?:pts?|pontos?)"
        r"(?:\s*(?:por|a cada)\s*(?:R\$?\s*)?1(?:,00)?|\s*/\s*real|\s+por\s+real)?",
        re.I,
    )
    return list(pattern.finditer(text or ""))


def point_matches(text):
    comparable_text = strip_accents(text or "")
    pattern = re.compile(
        r"(?P<ate>ate\s+)?(?P<number>\d{1,3}(?:[,.]\d+)?)\s*(?:pts?|pontos?)"
        r"(?:\s*(?:por|porr?\$?|a cada)\s*(?:R\$?\s*)?(?:1(?:,00)?|real)"
        r"|\s*/\s*real|\s+por\s+real)?",
        re.I,
    )
    return list(pattern.finditer(comparable_text))


def extract_points_from_context(text, keywords):
    lines = (text or "").splitlines()

    for line in lines:
        normalized = normalize_for_compare(line)
        matched_keywords = [keyword for keyword in keywords if keyword in normalized]
        if not matched_keywords:
            continue

        matches = point_matches(line)
        if not matches:
            continue

        comparable_line = strip_accents(line).lower()
        keyword_positions = [
            comparable_line.find(keyword)
            for keyword in matched_keywords
            if comparable_line.find(keyword) >= 0
        ]

        if not keyword_positions:
            return format_points(matches[0].group("number"))

        keyword_position = min(keyword_positions)
        best_match = min(
            matches,
            key=lambda match: min(
                abs(match.start() - keyword_position),
                abs(match.end() - keyword_position),
            ),
        )
        return format_points(best_match.group("number"))

    return ""


def extract_max_points(text):
    matches = point_matches(text)

    if not matches:
        return "", True

    values = []
    for match in matches:
        try:
            number = float(match.group("number").replace(",", "."))
        except ValueError:
            continue
        values.append((number, match))

    if not values:
        return "", True

    _number, best = max(values, key=lambda item: item[0])
    return format_points(best.group("number")), bool(best.group("ate"))


def extract_club_name(text, program=""):
    match = re.search(r"\bClube\s+[A-ZÀ-ÚA-Za-zÀ-ÿ0-9]+", text or "", re.I)
    if match:
        return normalize_spaces(match.group(0))

    if program in {"Livelo", "Esfera"} and re.search(r"\bclube\b", text or "", re.I):
        return f"Clube {program}"

    return ""


def extract_date_limit(text):
    patterns = [
        r"(?:v[aá]lid[ao]s?\s+at[eé]|promo[cç][aã]o\s+v[aá]lida\s+at[eé]|at[eé])\s*(\d{1,2}/\d{1,2}/\d{2,4})",
        r"(\d{1,2}/\d{1,2}/\d{2,4})",
    ]

    for pattern in patterns:
        match = re.search(pattern, text or "", re.I)
        if match:
            return normalize_date(match.group(1))

    return ""


def normalize_date(value):
    match = re.match(r"(\d{1,2})/(\d{1,2})/(\d{2,4})", value or "")
    if not match:
        return value or ""

    day = int(match.group(1))
    month = int(match.group(2))
    year = int(match.group(3))
    if year < 100:
        year += 2000

    return f"{day:02d}/{month:02d}/{year:04d}"


def normalize_partial_date(value, fallback_date=""):
    value = normalize_spaces(value or "")
    fallback_match = re.match(r"(\d{1,2})/(\d{1,2})/(\d{2,4})", fallback_date or "")

    if re.match(r"^\d{1,2}$", value) and fallback_match:
        value = f"{value}/{fallback_match.group(2)}/{fallback_match.group(3)}"
    elif re.match(r"^\d{1,2}/\d{1,2}$", value) and fallback_match:
        value = f"{value}/{fallback_match.group(3)}"

    return normalize_date(value)


def extract_date_period(text):
    comparable_text = strip_accents(text or "")

    single_date_patterns = [
        r"(?:campanha\s+)?valid[ao]s?\s+em\s+(\d{1,2}/\d{1,2}/\d{2,4})",
        r"(?:promocao|oferta|campanha)[^\n.]{0,40}\s+valid[ao]s?\s+em\s+(\d{1,2}/\d{1,2}/\d{2,4})",
    ]

    for pattern in single_date_patterns:
        match = re.search(pattern, comparable_text, re.I)
        if match:
            date = normalize_date(match.group(1))
            return {
                "validade_tipo": "single_date",
                "data_inicio": date,
                "data_fim": date,
                "matched_text": normalize_spaces(match.group(0)),
                "strategy": "Validade em data única.",
            }

    period_patterns = [
        r"(?:campanha\s+)?valid[ao]s?\s+de\s+(\d{1,2}(?:/\d{1,2}(?:/\d{2,4})?)?)\s+(?:a|ate)\s+(\d{1,2}/\d{1,2}/\d{2,4})",
        r"(?:promocao|oferta|campanha)[^\n.]{0,40}\s+de\s+(\d{1,2}(?:/\d{1,2}(?:/\d{2,4})?)?)\s+(?:a|ate)\s+(\d{1,2}/\d{1,2}/\d{2,4})",
        r"\bde\s+(\d{1,2}/\d{1,2}/\d{2,4})\s+(?:a|ate)\s+(\d{1,2}/\d{1,2}/\d{2,4})",
    ]

    for pattern in period_patterns:
        match = re.search(pattern, comparable_text, re.I)
        if match:
            end_date = normalize_date(match.group(2))
            return {
                "validade_tipo": "date_range",
                "data_inicio": normalize_partial_date(match.group(1), end_date),
                "data_fim": end_date,
                "matched_text": normalize_spaces(match.group(0)),
                "strategy": "Periodo explicito da campanha",
            }

    limit_patterns = [
        r"(?:valid[ao]s?\s+ate|promocao\s+valida\s+ate|promocao\s+ate|ate)\s*(\d{1,2}/\d{1,2}/\d{2,4})",
        r"(\d{1,2}/\d{1,2}/\d{2,4})",
    ]

    for pattern in limit_patterns:
        match = re.search(pattern, comparable_text, re.I)
        if match:
            return {
                "validade_tipo": "until_date",
                "data_inicio": "",
                "data_fim": normalize_date(match.group(1)),
                "matched_text": normalize_spaces(match.group(0)),
                "strategy": "Data limite localizada no OCR",
            }

    return {
        "validade_tipo": "",
        "data_inicio": "",
        "data_fim": "",
        "matched_text": "",
        "strategy": "Periodo nao identificado com data absoluta",
    }


def extract_date_limit(text):
    return extract_date_period(text).get("data_fim", "")


def extract_specific_category(text):
    normalized = normalize_for_compare(text)

    if "marketplace" in normalized and "gift card" in normalized:
        return "Marketplace e gift card"
    if "marketplace" in normalized:
        return "Marketplace"
    if "gift card" in normalized or "giftcard" in normalized:
        return "Gift card"

    return ""


def extract_payment_methods(text):
    for line in (text or "").splitlines():
        normalized = normalize_for_compare(line)
        if "pagamento" not in normalized and "pagamentos" not in normalized:
            continue

        line = re.sub(r"^.*?(?:pagamentos?\s+aceitos?|formas?\s+de\s+pagamento)\s*:?", "", line, flags=re.I)
        line = normalize_spaces(line.strip(" -:;"))
        return line

    return ""


def has_rule(text, keywords):
    normalized = normalize_for_compare(text)
    return any(keyword in normalized for keyword in keywords)


DESCRIPTION_PATTERNS = [
    (r"\bprimeira\s+compra\b", "Primeira compra"),
    (r"\bdemais\s+clientes\b", "Demais clientes"),
    (r"\bclientes?\s+comuns?\b", "Clientes comuns"),
    (r"\bnao\s+assinantes?\b", "Nao assinantes"),
    (r"\bassinat(?:e|es|ura)s?(?:\s+do|\s+de)?\s+clube\b", "Assinantes Clube"),
    (r"\bassinat(?:e|es|ura)s?\b", "Assinantes"),
    (r"\bclube\s+[a-z0-9]+\b", None),
    (r"\bmarketplace\b", "Marketplace"),
    (r"\bgift\s*card\b", "Gift card"),
    (r"\bcategoria\s+especifica\b", "Categoria especifica"),
]


def title_from_match(value):
    small_words = {"de", "do", "da", "dos", "das", "e"}
    words = []
    for word in normalize_spaces(value or "").split(" "):
        lowered = word.lower()
        words.append(lowered if lowered in small_words else lowered.capitalize())
    return " ".join(words)


def split_rule_candidates(text):
    candidates = []
    lines = [line for line in (text or "").splitlines() if line.strip()]
    candidates.extend(re.split(r"[.;]", re.sub(r"\s*\n\s*", " ", text or "")))
    candidates.extend(lines)
    return [normalize_spaces(candidate) for candidate in candidates if candidate.strip()]


def infer_rule_description(sentence, point_match):
    sentence_ascii = strip_accents(sentence or "").lower()
    candidates = []

    for pattern, label in DESCRIPTION_PATTERNS:
        for match in re.finditer(pattern, sentence_ascii, re.I):
            if match.start() >= point_match.end():
                distance = match.start() - point_match.end()
            else:
                distance = point_match.start() - match.end() + 60

            description = label or title_from_match(match.group(0))
            candidates.append((distance, description))

    if not candidates:
        return ""

    _distance, description = min(candidates, key=lambda item: item[0])
    return description


def add_bonus_rule(rules, description, points):
    description = normalize_spaces(description or "")
    points = format_points(points)

    if not description or not points:
        return

    key = (normalize_for_compare(description), points)
    existing_keys = {
        (normalize_for_compare(rule.get("descricao", "")), rule.get("pontuacao", ""))
        for rule in rules
    }

    if key not in existing_keys:
        rules.append({"descricao": description, "pontuacao": points})


def extract_bonus_rules(text):
    rules = []

    for sentence in split_rule_candidates(text):
        matches = point_matches(sentence)

        if not matches:
            continue

        for match in matches:
            description = infer_rule_description(sentence, match)
            add_bonus_rule(rules, description, match.group("number"))

    return rules


def apply_legacy_bonus_fields(data):
    for rule in data.get("regras_pontuacao", []):
        description = rule.get("descricao", "")
        points = rule.get("pontuacao", "")
        normalized = normalize_for_compare(description)

        if any(keyword in normalized for keyword in ["clube", "assinante", "premium"]):
            data["pontuacao_clube"] = data.get("pontuacao_clube") or points
            if "clube" in normalized and not data.get("nome_clube"):
                data["nome_clube"] = description

        if "demais" in normalized or "nao assinante" in normalized or "cliente comum" in normalized:
            data["pontuacao_demais_clientes"] = data.get("pontuacao_demais_clientes") or points

        if any(keyword in normalized for keyword in ["marketplace", "gift card", "categoria"]):
            data["pontuacao_categoria_especifica"] = (
                data.get("pontuacao_categoria_especifica") or points
            )
            data["categoria_especifica"] = data.get("categoria_especifica") or description


def extract_coupon(text):
    collapsed_text = normalize_spaces(re.sub(r"\s+", " ", text or ""))
    comparable_text = strip_accents(collapsed_text)

    action_pattern = re.compile(
        r"\b(use|utilize|cole|insira|ative(?:\s+e\s+use)?)\s+(?:o\s+)?cupom\s+([A-Z0-9_-]{3,})\b",
        re.I,
    )
    fallback_patterns = [
        re.compile(r"\bpromocao\s+valida\s+com\s+(?:o\s+)?cupom\s+([A-Z0-9_-]{3,})\b", re.I),
        re.compile(r"\bcupom\s*:?\s*([A-Z0-9_-]{3,})\b", re.I),
    ]

    action_matches = []
    for match in action_pattern.finditer(comparable_text):
        code = match.group(2).upper()
        if code in INVALID_COUPON_CODES:
            continue

        action_matches.append(
            {
                "cupom_obrigatorio": True,
                "cupom": code,
                "matched_text": normalize_spaces(match.group(0)),
                "strategy": "Expressao obrigatoria com cupom",
                "diagnostic": "",
                "action": normalize_for_compare(match.group(1)),
            }
        )

    if action_matches:
        preferred = next(
            (item for item in action_matches if item.get("action") == "use"),
            action_matches[0],
        )
        preferred.pop("action", None)
        return preferred

    for pattern in fallback_patterns:
        match = pattern.search(comparable_text)
        if not match:
            continue

        code = match.group(1).upper()
        if code in INVALID_COUPON_CODES:
            continue

        return {
            "cupom_obrigatorio": True,
            "cupom": code,
            "matched_text": normalize_spaces(match.group(0)),
            "strategy": "Codigo localizado apos o termo cupom",
            "diagnostic": "",
        }

    if re.search(r"\b(?:use|utilize|cole|insira)\s+(?:o\s+)?cupom\b|\bcupom\s+obrigatorio\b|\bcupom\b", comparable_text, re.I):
        return {
            "cupom_obrigatorio": True,
            "cupom": "",
            "matched_text": "",
            "strategy": "Termo cupom localizado sem codigo seguro",
            "diagnostic": "Cupom mencionado, mas código não identificado com segurança.",
        }

    return {
        "cupom_obrigatorio": False,
        "cupom": "",
        "matched_text": "",
        "strategy": "Nenhuma exigencia de cupom localizada",
        "diagnostic": "",
    }


def extract_credit_deadline(text):
    comparable_text = strip_accents(text or "")
    match = re.search(
        r"pontos?\s+ser(?:ao|a|\?o)\s+creditad[oa]s?.{0,30}?"
        r"(?:ate|at\?)\s+(\d{1,3})\s*(?:dias?)?(?:\s+(corridos?))?\s+"
        r"(da|do|de|apos)\s+([^.\n]+)",
        comparable_text,
        re.I,
    )

    if not match:
        match = re.search(
            r"creditad[oa]s?.{0,40}?(?:ate|at\?)\s+(\d{1,3})\s*(?:dias?)?(?:\s+(corridos?))?\s+"
            r"(da|do|de|apos)\s+([^.\n]+)",
            comparable_text,
            re.I,
        )

    if not match:
        return {"prazo_credito": "", "matched_text": "", "strategy": "Prazo nao identificado"}

    corridos = " corridos" if match.group(2) else ""
    preposition = "apos" if match.group(3).lower() == "apos" else match.group(3).lower()
    preposition = "após" if preposition == "apos" else preposition
    tail = normalize_spaces(match.group(4).strip(" -:;"))

    return {
        "prazo_credito": f"Até {match.group(1)} dias{corridos} {preposition} {tail}",
        "matched_text": normalize_spaces(match.group(0)),
        "strategy": "Texto de credito dos pontos",
    }


def extract_observations(text):
    observations = []

    def add_observation(value):
        value = normalize_spaces(value)
        if value and value not in observations:
            observations.append(value)

    if has_rule(text, ["regulamento", "consulte o regulamento", "confira o regulamento"]):
        add_observation("Consulte o regulamento")

    add_observation("Acesse o parceiro através do link correto")
    add_observation("Evite usar outras abas ou comparadores de preço para pontuar")
    add_observation("Limpe seu carrinho no site do parceiro e adicione os produtos pelo link correto")

    return observations


def infer_template_mode(data):
    bonus_count = sum(
        1
        for key in [
            "pontuacao_clube",
            "pontuacao_demais_clientes",
            "pontuacao_categoria_especifica",
        ]
        if data.get(key)
    )
    if data.get("regras_pontuacao"):
        bonus_count = max(bonus_count, len(data.get("regras_pontuacao", [])))
    return "standard" if bonus_count >= 2 else "simple"


def has_debug_value(value):
    if isinstance(value, bool):
        return value
    if isinstance(value, list):
        return len(value) > 0
    return value not in ("", None, 0, 0.0)


def debug_value(value):
    if isinstance(value, list):
        lines = []
        for item in value:
            if isinstance(item, dict):
                points = item.get("pontuacao", "")
                description = item.get("descricao", "")
                lines.append(f"{points} pontos {description}".strip())
            else:
                lines.append(str(item))
        return "\n".join(lines)

    return value


def build_trace_item(label, value, matched_text="", strategy="", found=None, failure_reason=""):
    is_found = has_debug_value(value) if found is None else found
    return {
        "label": label,
        "status": "found" if is_found else "ocr_miss",
        "error_type": None if is_found else "OCR_MISS",
        "value": debug_value(value) if is_found else "",
        "matched_text": matched_text if is_found else "",
        "candidate_text": "" if is_found else matched_text,
        "source_type": "ocr",
        "source_label": "OCR",
        "raw_present": bool(matched_text),
        "parser_found": is_found,
        "attempted_strategy": strategy,
        "failure_reason": "" if is_found else failure_reason,
    }


def first_line_with(text, keywords):
    for line in (text or "").splitlines():
        normalized = normalize_for_compare(line)
        if any(keyword in normalized for keyword in keywords):
            return normalize_spaces(line)
    return ""


def first_points_line(text):
    for line in (text or "").splitlines():
        if point_matches(line):
            return normalize_spaces(line)
    return ""


def build_promotion_debug(full_text, data, traces):
    rules_text = debug_value(data.get("regras_pontuacao", []))
    date_matched = traces.get("date", {}).get("matched_text", "")
    semantic_dom = build_points_promotion_semantic_dom(full_text or "")

    field_trace = {
        "programa": build_trace_item(
            "Programa",
            data.get("programa"),
            traces.get("programa", {}).get("matched_text", ""),
            traces.get("programa", {}).get("strategy", "Busca por programa conhecido"),
        ),
        "parceiro": build_trace_item(
            "Parceiro",
            data.get("parceiro"),
            traces.get("parceiro", {}).get("matched_text", ""),
            traces.get("parceiro", {}).get("strategy", "Busca por parceiro conhecido"),
        ),
        "pontuacao_maxima": build_trace_item(
            "Pontuacao principal",
            data.get("pontuacao_maxima"),
            first_points_line(full_text),
            "Maior pontuacao por real localizada no OCR",
        ),
        "regras_pontuacao": build_trace_item(
            "Pontuacao secundaria",
            data.get("regras_pontuacao", []),
            first_line_with(full_text, ["primeira compra", "demais clientes", "clube", "assinante"]),
            "Pontos associados a grupos de clientes no entorno textual",
        ),
        "cupom_obrigatorio": build_trace_item(
            "Cupom obrigatorio",
            data.get("cupom_obrigatorio"),
            traces.get("cupom", {}).get("matched_text", ""),
            traces.get("cupom", {}).get("strategy", "Busca por uso obrigatorio de cupom"),
            found=data.get("cupom_obrigatorio"),
            failure_reason=traces.get("cupom", {}).get("diagnostic", ""),
        ),
        "cupom": build_trace_item(
            "Cupom",
            data.get("cupom"),
            traces.get("cupom", {}).get("matched_text", ""),
            "Codigo em caixa alta depois do termo cupom",
            found=bool(data.get("cupom")),
            failure_reason=traces.get("cupom", {}).get("diagnostic", ""),
        ),
        "validade_tipo": build_trace_item(
            "Tipo de validade",
            data.get("validade_tipo"),
            date_matched,
            traces.get("date", {}).get("strategy", "Busca por tipo de validade"),
        ),
        "data_inicio": build_trace_item(
            "Data inicio",
            data.get("data_inicio"),
            date_matched,
            traces.get("date", {}).get("strategy", "Busca por periodo da campanha"),
        ),
        "data_fim": build_trace_item(
            "Data fim",
            data.get("data_fim"),
            date_matched,
            traces.get("date", {}).get("strategy", "Busca por periodo da campanha"),
        ),
        "prazo_credito": build_trace_item(
            "Prazo de credito",
            data.get("prazo_credito"),
            traces.get("prazo", {}).get("matched_text", ""),
            traces.get("prazo", {}).get("strategy", "Busca por prazo de credito"),
        ),
    }

    return {
        "source_type": "promotion_points_campaign",
        "source_types": ["ocr"],
        "source_labels": ["OCR"],
        "detected_program": data.get("programa", ""),
        "raw_text_original": full_text or "",
        "normalized_text": full_text or "",
        "semanticDom": semantic_dom.to_dict(),
        "blocks": {
            "summary": "\n".join((full_text or "").splitlines()[:8]),
            "rules": rules_text,
            "coupon": traces.get("cupom", {}).get("matched_text", ""),
        },
        "field_trace": field_trace,
        "parser_debug": {
            "cupom_diagnostic": traces.get("cupom", {}).get("diagnostic", ""),
        },
    }


def parse_promocoes_pontos_text(text, message="", link=""):
    full_text = "\n".join(part for part in [text or "", message or ""] if part)
    full_text = clean_text_for_parser(full_text)
    data = empty_promotion_points()
    traces = {}

    program, program_match, program_strategy = extract_program_details(full_text)
    data["programa"] = program
    traces["programa"] = {
        "matched_text": program_match,
        "strategy": program_strategy,
    }

    partner, partner_match, partner_strategy = extract_partner_details(
        full_text,
        data["programa"],
    )
    data["parceiro"] = partner
    traces["parceiro"] = {
        "matched_text": partner_match,
        "strategy": partner_strategy,
    }

    data["pontuacao_maxima"], data["usar_ate"] = extract_max_points(full_text)
    data["pontuacao_principal"] = data["pontuacao_maxima"]
    date_period = extract_date_period(full_text)
    data["validade_tipo"] = date_period["validade_tipo"]
    data["data_inicio"] = date_period["data_inicio"]
    data["data_fim"] = date_period["data_fim"]
    data["data_limite"] = data["data_fim"]
    traces["date"] = date_period

    coupon = extract_coupon(full_text)
    data["cupom_obrigatorio"] = coupon["cupom_obrigatorio"]
    data["cupom"] = coupon["cupom"]
    traces["cupom"] = coupon

    prazo = extract_credit_deadline(full_text)
    data["prazo_credito"] = prazo["prazo_credito"]
    traces["prazo"] = prazo

    data["regras_pontuacao"] = extract_bonus_rules(full_text)
    data["pontuacao_secundaria"] = [
        {
            "pontuacao": rule.get("pontuacao", ""),
            "publico": rule.get("descricao", ""),
        }
        for rule in data["regras_pontuacao"]
    ]
    data["link"] = extract_link(full_text, link)
    data["nome_clube"] = extract_club_name(full_text, data["programa"])
    data["pontuacao_clube"] = extract_points_from_context(
        full_text,
        ["clube", "assinante", "premium"],
    )
    data["pontuacao_demais_clientes"] = extract_points_from_context(
        full_text,
        ["demais", "clientes", "nao assinantes"],
    )
    data["categoria_especifica"] = extract_specific_category(full_text)

    if data["categoria_especifica"]:
        data["pontuacao_categoria_especifica"] = extract_points_from_context(
            full_text,
            ["marketplace", "gift card", "giftcard", "categoria"],
        )

    apply_legacy_bonus_fields(data)

    data["valido_vendidos_entregues_parceiro"] = has_rule(
        full_text,
        ["vendidos e entregues", "vendido e entregue"],
    )
    data["formas_pagamento"] = extract_payment_methods(full_text)
    data["esvaziar_carrinho"] = has_rule(
        full_text,
        ["esvaziar carrinho", "carrinho vazio"],
    ) or True
    data["gravar_processo"] = has_rule(
        full_text,
        ["gravar", "grave o processo", "filmagem", "grava o processo"],
    )
    data["conferir_regulamento"] = has_rule(
        full_text,
        ["regulamento", "confira o regulamento"],
    )
    data["observacoes"] = extract_observations(full_text)
    data["template_mode"] = infer_template_mode(data)
    data["_debug"] = build_promotion_debug(full_text, data, traces)

    return data
