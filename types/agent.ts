export type AgentId =
  | "orcamento_viagem_whatsapp"
  | "checkin_mrl"
  | "hotel_do"
  | "especialista_emissoes_vip"
  | "editor_promocoes_pontos"
  | "importar_bilhete_iddas";

export type AgentConfig = {
  id: AgentId;
  label: string;
  title: string;
  description: string;
  requiresUpload: boolean;
  allowedFileTypes: string[];
  hasModeSelector?: boolean;
  modes?: string[];
  extractButtonLabel: string;
  generateButtonLabel: string;
  uploadLabel: string;
  textPlaceholder: string;
};

export type OcrToken = {
  text: string;
  confidence: number;
  left: number;
  top: number;
  width: number;
  height: number;
  page_num?: number;
  block_num?: number;
  line_num?: number;
  word_num?: number;
};

export type ExtractionFieldStatus =
  | "found"
  | "ocr_miss"
  | "missed_by_parser"
  | "frontend_mapping_miss"
  | "low_confidence_ocr"
  | "partial_ocr_candidate";

export type ExtractionFieldTrace = {
  label?: string;
  status: ExtractionFieldStatus;
  error_type?: string | null;
  value?: unknown;
  matched_text?: string;
  candidate_text?: string;
  source_type?: string;
  source_label?: string;
  source_block?: string;
  raw_present?: boolean;
  parser_found?: boolean;
  frontend_received?: boolean;
  attempted_strategy?: string;
  failure_reason?: string;
  winning_candidate?: ExtractionCandidateDebug | null;
  discarded_candidates?: ExtractionCandidateDebug[];
  choice_reason?: string;
  normalization?: {
    raw?: string;
    normalized?: string;
  };
};

export type ExtractionCandidateDebug = {
  field?: string;
  value?: unknown;
  source?: string;
  sourceBlock?: string;
  strategy?: string;
  confidence?: number;
  evidence?: string[];
  raw?: string;
  normalized?: string;
  normalizationApplied?: boolean;
  rejectionReason?: string;
};

export type ExtractionDebug = {
  source_type?: string;
  source_types?: string[];
  source_labels?: string[];
  detected_program?: string;
  detected_layout?: string;
  regional_strategy?: string;
  confidence_score?: number;
  regions?: Array<{
    filename?: string;
    name?: string;
    kind?: string;
    box?: number[];
    config?: string;
    confidence?: number | null;
    chars?: number;
    debug_path?: string;
    text?: string;
  }>;
  detected_airline?: string;
  manual_airline?: string;
  raw_text_original?: string;
  normalized_text?: string;
  ocr_confidence_summary?: {
    mean?: number | null;
    low_confidence_threshold?: number;
    low_confidence_tokens?: OcrToken[];
    tokens?: OcrToken[];
  };
  blocks?: {
    summary?: string;
    outbound?: string;
    return?: string;
    rules?: string;
    coupon?: string;
  };
  blocks_detected?: string[];
  semantic_blocks?: Record<string, string>;
  field_trace?: Record<string, ExtractionFieldTrace>;
  field_candidates?: Record<string, ExtractionCandidateDebug[]>;
  candidate_decisions?: Record<
    string,
    {
      winner?: ExtractionCandidateDebug | null;
      discarded?: ExtractionCandidateDebug[];
      choiceReason?: string;
    }
  >;
  normalizations?: Array<{
    field?: string;
    raw?: string;
    normalized?: string;
    sourceBlock?: string;
  }>;
  validations?: string[];
  parser_debug?: Record<string, unknown>;
};

export type ExtractResponse = {
  success: boolean;
  rawText?: string;
  raw_text?: string;
  rawTexts?: Array<{
    filename: string;
    content_type?: string;
    raw_text: string;
    source_type: string;
    ocr_confidence_summary?: ExtractionDebug["ocr_confidence_summary"];
  }>;
  raw_texts?: Array<{
    filename: string;
    content_type?: string;
    raw_text: string;
    source_type: string;
    ocr_confidence_summary?: ExtractionDebug["ocr_confidence_summary"];
  }>;
  warning?: string | null;
  data?: Record<string, unknown>;
  debug?: ExtractionDebug;
  error?: string;
};

export type GenerateResponse = {
  success: boolean;
  output?: string;
  error?: string;
};
