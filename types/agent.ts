export type AgentId =
  | "orcamento_viagem_whatsapp"
  | "checkin_mrl"
  | "hotel_do";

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

export type ExtractResponse = {
  success: boolean;
  rawText?: string;
  raw_text?: string;
  rawTexts?: Array<{
    filename: string;
    content_type?: string;
    raw_text: string;
    source_type: string;
  }>;
  raw_texts?: Array<{
    filename: string;
    content_type?: string;
    raw_text: string;
    source_type: string;
  }>;
  warning?: string | null;
  data?: Record<string, unknown>;
  error?: string;
};

export type GenerateResponse = {
  success: boolean;
  output?: string;
  error?: string;
};
