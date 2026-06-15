import { AgentConfig, AgentId } from "@/types/agent";

export const agents: Record<AgentId, AgentConfig> = {
  orcamento_viagem_whatsapp: {
    id: "orcamento_viagem_whatsapp",
    label: "Orçamentos - Azul Viagens",
    title: "Orçamentos - Azul Viagens",
    description:
      "Extraia dados de prints ou PDFs de orçamento e gere mensagens comerciais para WhatsApp.",
    requiresUpload: true,
    allowedFileTypes: [
      "image/jpeg",
      "image/png",
      "image/webp",
      "application/pdf",
    ],
    hasModeSelector: true,
    modes: ["ORÇAMENTO", "GRUPO"],
    extractButtonLabel: "Extrair dados",
    generateButtonLabel: "Gerar mensagem",
    uploadLabel: "Envie o print ou PDF do orçamento",
    textPlaceholder:
      "Ex: corrigir destino, valor, data da postagem, informações adicionais...",
  },
  checkin_mrl: {
    id: "checkin_mrl",
    label: "Check-in",
    title: "Check-in MRL Travel",
    description:
      "Extraia dados de cartões de embarque e gere mensagens pré-embarque.",
    requiresUpload: true,
    allowedFileTypes: [
      "image/jpeg",
      "image/png",
      "image/webp",
      "application/pdf",
    ],
    hasModeSelector: false,
    modes: [],
    extractButtonLabel: "Extrair dados",
    generateButtonLabel: "Gerar mensagem de check-in",
    uploadLabel: "Envie o cartão de embarque",
    textPlaceholder:
      "Ex: destino final, observações do cliente, informação adicional...",
  },
  hotel_do: {
    id: "hotel_do",
    label: "HOTEL DO",
    title: "HOTEL DO",
    description:
      "Extraia dados de orçamento de hotel/viagem e gere uma mensagem comercial pronta para WhatsApp.",
    requiresUpload: false,
    allowedFileTypes: [
      "image/jpeg",
      "image/png",
      "image/webp",
      "application/pdf",
    ],
    hasModeSelector: false,
    modes: [],
    extractButtonLabel: "Extrair dados",
    generateButtonLabel: "Gerar mensagem",
    uploadLabel: "Envie imagem, PDF ou cole o texto do orçamento",
    textPlaceholder:
      "Cole aqui o texto do orçamento ou adicione observações complementares...",
  },
  especialista_emissoes_vip: {
    id: "especialista_emissoes_vip",
    label: "Orçamentos de Viagens",
    title: "Orçamentos de Viagens",
    description:
      "Analise prints de passagens em milhas, confira os cálculos e gere ofertas promocionais prontas para WhatsApp.",
    requiresUpload: false,
    allowedFileTypes: [
      "image/jpeg",
      "image/png",
      "image/webp",
      "application/pdf",
    ],
    hasModeSelector: false,
    modes: [],
    extractButtonLabel: "Extrair dados",
    generateButtonLabel: "Gerar oferta",
    uploadLabel: "Envie prints ou PDFs das passagens em milhas",
    textPlaceholder:
      "Ex: ano da viagem, correções de destino, taxa, milhas ou observações complementares...",
  },
  editor_promocoes_pontos: {
    id: "editor_promocoes_pontos",
    label: "Promoções de Pontuação",
    title: "Promoções de Pontuação",
    description:
      "Transforme prints de campanhas de pontos em textos promocionais padronizados e prontos para publicação.",
    requiresUpload: false,
    allowedFileTypes: [
      "image/jpeg",
      "image/png",
      "image/webp",
      "application/pdf",
    ],
    hasModeSelector: false,
    modes: [],
    extractButtonLabel: "Extrair dados",
    generateButtonLabel: "Gerar texto",
    uploadLabel: "Envie prints ou PDFs da campanha promocional",
    textPlaceholder:
      "Cole regras da promoção, condições, datas, link ou observações que não apareceram no print...",
  },
  importar_bilhete_iddas: {
    id: "importar_bilhete_iddas",
    label: "Reservas IDDAS",
    title: "Cadastrar Reserva via Link IDDAS",
    description:
      "Cole o link da reserva IDDAS para extrair HTML, revisar voos, hoteis e passageiros e criar a reserva local.",
    requiresUpload: false,
    allowedFileTypes: [],
    hasModeSelector: false,
    modes: [],
    extractButtonLabel: "Extrair reserva",
    generateButtonLabel: "Criar reserva",
    uploadLabel: "Cole o link da reserva",
    textPlaceholder: "https://agencia.iddas.com.br/reserva/np8v6",
  },
};

export const agentIds = Object.keys(agents) as AgentId[];

export function getAgent(id: AgentId): AgentConfig | undefined {
  return agents[id];
}

export function isValidAgentId(id: string): id is AgentId {
  return id in agents;
}
