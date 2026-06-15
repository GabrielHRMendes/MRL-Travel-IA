from dataclasses import dataclass
from typing import Optional


@dataclass
class OcrToken:
    text: str
    x: Optional[float] = None
    y: Optional[float] = None
    width: Optional[float] = None
    height: Optional[float] = None
    confidence: Optional[float] = None

    @classmethod
    def from_value(cls, value):
        if isinstance(value, cls):
            return value
        if isinstance(value, str):
            return cls(text=value)
        if isinstance(value, dict):
            return cls(
                text=str(value.get("text", "")),
                x=value.get("x"),
                y=value.get("y"),
                width=value.get("width"),
                height=value.get("height"),
                confidence=value.get("confidence"),
            )
        return cls(text=str(value or ""))

    def to_dict(self):
        return {
            "text": self.text,
            "x": self.x,
            "y": self.y,
            "width": self.width,
            "height": self.height,
            "confidence": self.confidence,
        }


def normalize_ocr_tokens(tokens):
    return [OcrToken.from_value(token) for token in tokens or []]
