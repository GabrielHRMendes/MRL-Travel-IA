import { NextRequest, NextResponse } from "next/server";
import { isValidAgentId } from "@/lib/agents";

export const dynamic = "force-dynamic";

const ALLOWED_MIME_TYPES = [
  "image/jpeg",
  "image/png",
  "image/webp",
  "application/pdf",
];
const MAX_FILE_SIZE = 10 * 1024 * 1024;
const EXTRACTOR_TIMEOUT_MS = 60000;

type PythonExtractorResponse = {
  success: boolean;
  raw_text?: string;
  rawText?: string;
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
  debug?: Record<string, unknown>;
  error?: string;
};

async function fetchWithTimeout(url: string, options: RequestInit) {
  const controller = new AbortController();
  const timeout = setTimeout(() => controller.abort(), EXTRACTOR_TIMEOUT_MS);

  try {
    return await fetch(url, {
      ...options,
      signal: controller.signal,
    });
  } finally {
    clearTimeout(timeout);
  }
}

export async function POST(request: NextRequest) {
  try {
    const incomingFormData = await request.formData();
    const agentId = String(
      incomingFormData.get("agent_id") || incomingFormData.get("module_id") || ""
    );
    const mode = String(incomingFormData.get("mode") || "ORÇAMENTO");
    const message = String(incomingFormData.get("message") || "");
    const text = String(incomingFormData.get("text") || "");
    const rawTextInput = String(incomingFormData.get("raw_text_input") || "");
    const manualText =
      [rawTextInput, text, message].find((value) => value.trim())?.trim() || "";
    const airlineMode = String(incomingFormData.get("airline_mode") || "");
    const debug = String(incomingFormData.get("debug") || "");
    const link = String(incomingFormData.get("link") || "");
    const legacyFile = incomingFormData.get("file");
    const filesFromMulti = incomingFormData
      .getAll("files")
      .filter((value): value is File => value instanceof File);
    const files = [...filesFromMulti];

    if (legacyFile instanceof File) {
      files.push(legacyFile);
    }

    const dedupedFiles = files.filter(
      (file, index, allFiles) =>
        allFiles.findIndex(
          (candidate) =>
            candidate.name === file.name &&
            candidate.size === file.size &&
            candidate.type === file.type
        ) === index
    );

    const hasFile = dedupedFiles.length > 0;

    if (!agentId || !isValidAgentId(agentId)) {
      return NextResponse.json(
        { success: false, error: "Modulo invalido." },
        { status: 400 }
      );
    }

    if (!hasFile && !manualText.trim()) {
      return NextResponse.json(
        {
          success: false,
          error: "Envie um arquivo ou cole o texto da cotação.",
        },
        { status: 400 }
      );
    }

    for (const file of dedupedFiles) {
      if (!ALLOWED_MIME_TYPES.includes(file.type)) {
        return NextResponse.json(
          {
            success: false,
            error: `Tipo de arquivo nao suportado: ${file.type}. Envie JPG, PNG, WEBP ou PDF.`,
          },
          { status: 400 }
        );
      }

      if (file.size > MAX_FILE_SIZE) {
        const sizeMB = (file.size / (1024 * 1024)).toFixed(1);
        return NextResponse.json(
          {
            success: false,
            error: `Arquivo muito grande (${sizeMB}MB). Maximo: 10MB.`,
          },
          { status: 400 }
        );
      }
    }

    const extractorUrl = process.env.EXTRACTOR_URL || "http://localhost:8000";
    const endpoint =
      agentId === "orcamento_viagem_whatsapp"
        ? `${extractorUrl}/extract/budget`
        : agentId === "hotel_do"
          ? `${extractorUrl}/extract/hotel-do`
          : agentId === "especialista_emissoes_vip"
            ? `${extractorUrl}/extract/emissoes-vip`
            : agentId === "editor_promocoes_pontos"
              ? `${extractorUrl}/extract/promocoes-pontos`
              : `${extractorUrl}/extract/checkin`;

    const outboundFormData = new FormData();

    if (hasFile) {
      if (
        agentId === "orcamento_viagem_whatsapp" ||
        agentId === "hotel_do" ||
        agentId === "especialista_emissoes_vip" ||
        agentId === "editor_promocoes_pontos" ||
        agentId === "checkin_mrl"
      ) {
        for (const file of dedupedFiles) {
          outboundFormData.append("files", file, file.name);
        }
      } else {
        outboundFormData.append("file", dedupedFiles[0], dedupedFiles[0].name);
      }
    }

    outboundFormData.append("message", manualText);
    outboundFormData.append("text", manualText);
    outboundFormData.append("raw_text_input", manualText);

    if (debug) {
      outboundFormData.append("debug", debug);
    }

    if (agentId === "orcamento_viagem_whatsapp") {
      outboundFormData.append("mode", mode);
    }

    if (agentId === "hotel_do") {
      outboundFormData.append("text", manualText);
    }

    if (agentId === "especialista_emissoes_vip") {
      outboundFormData.append("airline_mode", airlineMode || mode);
      outboundFormData.append("mode", airlineMode || mode);
      outboundFormData.append("text", manualText);
    }

    if (agentId === "editor_promocoes_pontos") {
      outboundFormData.append("text", manualText);
      outboundFormData.append("link", link);
    }

    const response = await fetchWithTimeout(endpoint, {
      method: "POST",
      body: outboundFormData,
    });

    const result = (await response.json()) as PythonExtractorResponse;

    if (!response.ok || !result.success) {
      return NextResponse.json(
        {
          success: false,
          error:
            result.error || "Nao foi possivel extrair os dados no servico Python.",
        },
        { status: response.ok ? 500 : response.status }
      );
    }

    return NextResponse.json({
      success: result.success,
      warning: result.warning || null,
      rawText: result.rawText || result.raw_text || "",
      raw_text: result.raw_text || result.rawText || "",
      rawTexts: result.rawTexts || result.raw_texts || [],
      raw_texts: result.raw_texts || result.rawTexts || [],
      data: result.data || {},
      debug: result.debug,
    });
  } catch (error) {
    const message =
      error instanceof DOMException && error.name === "AbortError"
        ? "Tempo limite excedido ao chamar o servico Python de extracao."
        : error instanceof Error
          ? error.message
          : "Nao foi possivel extrair os dados do arquivo.";

    return NextResponse.json(
      {
        success: false,
        error: message,
      },
      { status: 502 }
    );
  }
}
