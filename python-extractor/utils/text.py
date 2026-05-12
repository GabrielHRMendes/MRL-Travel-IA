import re
import unicodedata


def strip_accents(value: str) -> str:
    return "".join(
        char
        for char in unicodedata.normalize("NFD", value or "")
        if unicodedata.category(char) != "Mn"
    )


def normalize_text(text: str) -> str:
    text = text or ""
    text = text.replace("\r", "\n").replace("\u00a0", " ")
    text = text.replace("–", "-").replace("—", "-").replace("−", "-")
    text = text.replace("â€“", "-").replace("â€”", "-").replace("âˆ’", "-")
    text = text.replace("“Ida", "Ida").replace("â€œIda", "Ida")
    text = text.replace('"Ida', "Ida").replace("'Ida", "Ida")
    text = text.replace("“Volta", "Volta").replace("â€œVolta", "Volta")
    text = text.replace('"Volta', "Volta").replace("'Volta", "Volta")
    text = re.sub(r"\bsem\s+escalas?\b", "Sem escalas", text, flags=re.I)
    text = re.sub(r"\bcafe\s+da\s+manha\b", "Café da manhã", text, flags=re.I)
    text = re.sub(r"[ \t]+", " ", text)

    lines = []
    for line in text.split("\n"):
        line = normalize_spaces(line)
        compact_label = re.sub(r"[^a-z]+", "", strip_accents(line).lower())

        if compact_label in {"ida", "lda"}:
            line = "Ida"
        elif compact_label == "volta":
            line = "Volta"

        lines.append(line)

    text = "\n".join(lines)
    text = re.sub(r"\n{2,}", "\n", text)
    return text.strip()


def normalize_spaces(value: str) -> str:
    return re.sub(r"[ \t]+", " ", value or "").strip()


def normalize_time(value: str) -> str:
    if not value or ":" not in value:
        return value or ""

    hour, minute = value.split(":", 1)

    try:
        return f"{int(hour):02d}:{minute.zfill(2)}"
    except ValueError:
        return value
