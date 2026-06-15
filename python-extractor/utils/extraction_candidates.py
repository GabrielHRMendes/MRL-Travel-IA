import re
from dataclasses import dataclass, field

from utils.text import normalize_spaces, normalize_time, strip_accents


@dataclass
class ExtractionCandidate:
    field: str
    value: str
    source: str
    strategy: str
    confidence: float
    evidence: list[str] = field(default_factory=list)

    def as_debug(self):
        return {
            "field": self.field,
            "value": self.value,
            "source": self.source,
            "sourceBlock": self.source,
            "strategy": self.strategy,
            "confidence": round(float(self.confidence), 3),
            "evidence": self.evidence,
        }


def best_candidate(candidates):
    candidates = [candidate for candidate in candidates if candidate and candidate.value]
    if not candidates:
        return None

    return max(candidates, key=lambda item: (item.confidence, len(item.value)))


def normalize_for_candidate_compare(value):
    value = strip_accents(value or "").lower()
    value = re.sub(r"[^a-z0-9/]+", " ", value)
    return normalize_spaces(value)


def collect_block_before_anchor(lines, anchor_index, max_lines=3, stop_predicate=None):
    block = []

    for index in range(anchor_index - 1, max(-1, anchor_index - max_lines - 1), -1):
        if index < 0:
            break

        line = normalize_spaces(lines[index])
        if not line:
            break
        if stop_predicate and stop_predicate(line):
            break

        block.insert(0, line)

    return block


def default_minute_fragment(value):
    folded = strip_accents(value or "").upper()
    folded = re.sub(r"[^A-Z0-9]", "", folded)

    if folded in {"AS", "A5", "4S", "S", "SS"}:
        return "45", True

    digits = re.sub(r"\D", "", folded)
    if len(digits) >= 2:
        return digits[-2:], False

    return "", False


def has_safe_flight_time_context(block):
    normalized = normalize_for_candidate_compare(block)
    return bool(
        re.search(r"\([A-Z]{3}\).{0,80}\([A-Z]{3}\)", block or "", re.I | re.S)
        or re.search(r"\b[A-Z]{3}\b.{0,40}\b[A-Z]{3}\b", block or "", re.S)
        or any(
            token in normalized
            for token in [
                "voo",
                "trocar esse voo",
                "passagem de ida",
                "passagem de volta",
                "direto",
                "sem escala",
                "operado pela",
            ]
        )
    )


def extract_time_candidates_from_block(
    block,
    *,
    field,
    source,
    allow_visual_minutes=False,
    infer_single_digit_11=False,
):
    candidates = []
    seen = set()
    safe_context = has_safe_flight_time_context(block)

    def add(position, value, strategy, confidence, evidence):
        if not value or value in seen:
            return
        seen.add(value)
        candidates.append(
            (
                position,
                ExtractionCandidate(
                    field=field,
                    value=value,
                    source=source,
                    strategy=strategy,
                    confidence=confidence,
                    evidence=evidence,
                ),
            )
        )

    for match in re.finditer(r"\b([01]?\d|2[0-3])[ \t]*[:hH][ \t]*([0-5]\d)\b", block or ""):
        context = block[max(0, match.start() - 24) : match.end() + 24]
        if re.search(r"\b\d{1,2}\s*h\s*\d{2}\s*m", context, re.I):
            continue
        add(
            match.start(),
            normalize_time(f"{match.group(1)}:{match.group(2)}"),
            "complete_time",
            0.99,
            [normalize_spaces(match.group(0))],
        )

    line_positions = []
    cursor = 0
    for line in (block or "").splitlines():
        line_positions.append((cursor, line))
        cursor += len(line) + 1

    for index, (position, line) in enumerate(line_positions):
        stripped = normalize_spaces(line)
        hour_match = re.fullmatch(r"([01]?\d|2[0-3])\s*:", stripped)
        plain_hour_match = re.fullmatch(r"([01]?\d|2[0-3])", stripped)
        if hour_match:
            hour_text = hour_match.group(1)
        elif plain_hour_match:
            hour_text = plain_hour_match.group(1)
        else:
            continue

        for _next_position, next_line in line_positions[index + 1 : index + 4]:
            minute, visual_minute = default_minute_fragment(next_line)
            if not minute or int(minute) > 59:
                continue
            if visual_minute and (not allow_visual_minutes or not safe_context):
                continue
            if len(hour_text) == 1 and not infer_single_digit_11 and not hour_match:
                continue

            hour = int(hour_text)
            hour_reconstructed = False
            if infer_single_digit_11 and len(hour_text) == 1 and hour == 1 and safe_context:
                hour = 11
                hour_reconstructed = True

            confidence = 0.9 if visual_minute or hour_reconstructed or hour_match else 0.82
            add(
                position,
                f"{hour:02d}:{int(minute):02d}",
                "fragmented_time_reconstruction",
                confidence,
                [stripped, normalize_spaces(next_line)],
            )
            break

    return [candidate for _position, candidate in sorted(candidates, key=lambda item: item[0])]
