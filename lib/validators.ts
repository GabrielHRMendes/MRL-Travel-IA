import { CheckinData } from "@/types/checkin";

const ALLOWED_MIME_TYPES = [
  "image/jpeg",
  "image/png",
  "image/webp",
  "application/pdf",
];

const MAX_FILE_SIZE = 10 * 1024 * 1024;

export function validateFile(file: File): { valid: boolean; error?: string } {
  if (!ALLOWED_MIME_TYPES.includes(file.type)) {
    return {
      valid: false,
      error: `Tipo de arquivo não suportado: ${file.type}. Envie JPG, PNG, WEBP ou PDF.`,
    };
  }

  if (file.size > MAX_FILE_SIZE) {
    const sizeMB = (file.size / (1024 * 1024)).toFixed(1);
    return {
      valid: false,
      error: `Arquivo muito grande (${sizeMB}MB). O tamanho máximo permitido é 10MB.`,
    };
  }

  return { valid: true };
}

export function validateAgentMode(
  agentId: string,
  mode: string | undefined,
  availableModes: string[]
): { valid: boolean; error?: string } {
  if (agentId === "orcamento_viagem_whatsapp") {
    if (!mode || !availableModes.includes(mode)) {
      return {
        valid: false,
        error: "Selecione o tipo de atendimento: ORÇAMENTO ou GRUPO.",
      };
    }
  }

  return { valid: true };
}

export function validateCheckinData(data: CheckinData): string | null {
  if (!data.passengerName.trim()) {
    return "Preencha o nome do passageiro antes de gerar a mensagem.";
  }

  if (!data.airline.trim()) {
    return "Preencha a companhia aérea antes de gerar a mensagem.";
  }

  if (!data.flightNumber.trim()) {
    return "Preencha o número do voo antes de gerar a mensagem.";
  }

  if (!data.origin.trim()) {
    return "Preencha a origem antes de gerar a mensagem.";
  }

  if (!data.destination.trim()) {
    return "Preencha o destino antes de gerar a mensagem.";
  }

  return null;
}
