from dataclasses import dataclass, field


@dataclass
class SemanticBlock:
    role: str
    text: str = ""
    confidence: float = 0.0
    fields: dict = field(default_factory=dict)
    evidence: dict = field(default_factory=dict)
    tokens: list = field(default_factory=list)
    children: list = field(default_factory=list)

    def get_child(self, role):
        for child in self.children:
            if child.role == role:
                return child
        return None

    def to_dict(self):
        return {
            "role": self.role,
            "text": self.text,
            "confidence": self.confidence,
            "fields": self.fields,
            "evidence": self.evidence,
            "tokens": [
                token.to_dict() if hasattr(token, "to_dict") else token
                for token in self.tokens
            ],
            "children": [child.to_dict() for child in self.children],
        }


@dataclass
class SemanticLayoutDom:
    source_type: str
    blocks: list = field(default_factory=list)
    enabled: bool = True
    raw_text: str = ""
    normalized_text: str = ""
    warnings: list = field(default_factory=list)
    confidence: dict = field(default_factory=dict)
    fields_extracted: list = field(default_factory=list)
    fields_from_fallback: list = field(default_factory=list)
    discarded_candidates: list = field(default_factory=list)
    confidence_by_field: dict = field(default_factory=dict)
    fallback_used: list = field(default_factory=list)

    def get_block(self, role):
        for block in self.blocks:
            if block.role == role:
                return block
        return None

    def blocks_built(self):
        return [block.role for block in self.blocks if block.text or block.fields or block.children]

    def extracted_fields(self):
        if self.fields_extracted:
            return self.fields_extracted

        fields = []
        for block in self.blocks:
            fields.extend(block.fields.keys())
            for child in block.children:
                fields.extend(f"{child.role}.{field}" for field in child.fields.keys())
        return sorted(set(fields))

    def to_dict(self):
        return {
            "enabled": self.enabled,
            "sourceType": self.source_type,
            "rawText": self.raw_text,
            "normalizedText": self.normalized_text,
            "blocksBuilt": self.blocks_built(),
            "fieldsExtracted": self.extracted_fields(),
            "fieldsFromFallback": self.fields_from_fallback,
            "discardedCandidates": self.discarded_candidates,
            "confidenceByField": self.confidence_by_field,
            "blocks": [block.to_dict() for block in self.blocks],
            "warnings": self.warnings,
            "confidence": self.confidence,
            "fallbackUsed": self.fallback_used,
        }
