import {
  PromotionPointsData,
  PromotionPointsRule,
} from "@/types/promocoesPontos";

function trim(value: string): string {
  return value.trim();
}

function hasValue(value: string): boolean {
  return trim(value).length > 0;
}

function normalizePointValue(value: string): string {
  const cleaned = trim(value);
  const match = cleaned.match(/\d{1,3}(?:[,.]\d+)?/);

  return match ? match[0] : cleaned;
}

function pointsLabel(value: string): string {
  const cleaned = trim(value);

  if (!cleaned) return "";
  if (/\bpontos?\b/i.test(cleaned)) return cleaned;

  const number = normalizePointValue(cleaned);
  return `${number} ${number === "1" ? "ponto" : "pontos"}`;
}

function pointsPerReal(value: string): string {
  return `${pointsLabel(value)} por real gasto`;
}

function headlinePoints(data: PromotionPointsData): string {
  const prefix = data.usarAte ? "Até " : "";
  return `${prefix}${pointsPerReal(data.pontuacaoMaxima)}`;
}

function normalizeForCompare(value: string): string {
  return trim(value)
    .normalize("NFD")
    .replace(/[\u0300-\u036f]/g, "")
    .toLowerCase();
}

function formatRuleDescription(description: string): string {
  const cleaned = trim(description);
  const normalized = normalizeForCompare(cleaned);

  if (!cleaned) return "compras elegíveis";
  if (normalized.startsWith("clube ")) return `assinantes do ${cleaned}`;

  return cleaned.toLowerCase();
}

function lineWithoutFinalPunctuation(value: string): string {
  return trim(value).replace(/[.;]+$/, "");
}

function pushUniqueLine(lines: string[], line: string) {
  const normalizedLine = normalizeForCompare(line);
  const alreadyExists = lines.some(
    (currentLine) => normalizeForCompare(currentLine) === normalizedLine
  );

  if (!alreadyExists) {
    lines.push(line);
  }
}

function hasLineContaining(lines: string[], keyword: string): boolean {
  const normalizedKeyword = normalizeForCompare(keyword);
  return lines.some((line) => normalizeForCompare(line).includes(normalizedKeyword));
}

function buildRuleLines(rules: PromotionPointsRule[]): string[] {
  return rules
    .filter((rule) => hasValue(rule.pontuacao))
    .map(
      (rule) =>
        `✅ ${pointsPerReal(rule.pontuacao)} para ${formatRuleDescription(
          rule.descricao
        )};`
    );
}

function buildLegacyBonusLines(data: PromotionPointsData): string[] {
  const lines: string[] = [];

  if (hasValue(data.pontuacaoClube)) {
    const suffix = hasValue(data.nomeClube)
      ? ` para assinantes do ${trim(data.nomeClube)}`
      : " para assinantes de clube";
    lines.push(`✅ ${pointsPerReal(data.pontuacaoClube)}${suffix};`);
  }

  if (hasValue(data.pontuacaoDemaisClientes)) {
    lines.push(
      `✅ ${pointsPerReal(data.pontuacaoDemaisClientes)} para demais clientes;`
    );
  }

  if (hasValue(data.pontuacaoCategoriaEspecifica)) {
    const category = hasValue(data.categoriaEspecifica)
      ? ` para ${trim(data.categoriaEspecifica).toLowerCase()}`
      : "";
    lines.push(`✅ ${pointsPerReal(data.pontuacaoCategoriaEspecifica)}${category};`);
  }

  return lines;
}

function buildBonusLines(data: PromotionPointsData): string[] {
  const ruleLines = buildRuleLines(data.regrasPontuacao);

  if (ruleLines.length > 0) {
    return ruleLines;
  }

  const legacyLines = buildLegacyBonusLines(data);

  if (legacyLines.length > 0) {
    return legacyLines;
  }

  return [`✅ Ganhe ${headlinePoints(data)} nas compras elegíveis.`];
}

function validityLine(data: PromotionPointsData): string {
  if (
    data.validadeTipo === "single_date" ||
    (hasValue(data.dataInicio) &&
      hasValue(data.dataFim) &&
      trim(data.dataInicio) === trim(data.dataFim))
  ) {
    return `🛒 Promoção válida em ${trim(data.dataFim || data.dataInicio)}.`;
  }

  if (hasValue(data.dataInicio) && hasValue(data.dataFim)) {
    return `🛒 Promoção válida de ${trim(data.dataInicio)} a ${trim(data.dataFim)}.`;
  }

  const limit = data.dataFim || data.dataLimite;
  return hasValue(limit) ? `🛒 Promoção válida até ${trim(limit)}.` : "";
}

function couponSection(data: PromotionPointsData): string {
  if (!data.cupomObrigatorio) {
    return "";
  }

  const coupon = trim(data.cupom);
  const couponText = coupon
    ? `Use o cupom ${coupon} no carrinho para garantir a pontuação promocional.`
    : "Cupom obrigatório mencionado, mas o código não foi identificado com segurança.";

  return `🎟 Cupom obrigatório:\n✅ ${couponText}`;
}

function buildImportantLines(data: PromotionPointsData): string[] {
  const lines: string[] = [];

  if (data.validoVendidosEntreguesParceiro && hasValue(data.parceiro)) {
    pushUniqueLine(
      lines,
      `✔️ Válido apenas para produtos vendidos e entregues pela ${trim(data.parceiro)};`
    );
  }

  if (hasValue(data.formasPagamento)) {
    pushUniqueLine(lines, `✔️ Pagamentos aceitos: ${trim(data.formasPagamento)};`);
  }

  if (hasValue(data.prazoCredito)) {
    pushUniqueLine(lines, `✔️ Prazo de crédito: ${trim(data.prazoCredito)};`);
  }

  for (const observation of data.observacoes) {
    if (hasValue(observation)) {
      pushUniqueLine(lines, `✔️ ${lineWithoutFinalPunctuation(observation)};`);
    }
  }

  if (data.esvaziarCarrinho && !hasLineContaining(lines, "carrinho")) {
    pushUniqueLine(lines, "✔️ Limpe o carrinho antes de comprar;");
  }

  if (data.gravarProcesso) {
    pushUniqueLine(lines, "✔️ Grave o processo da compra;");
  }

  if (data.conferirRegulamento && !hasLineContaining(lines, "regulamento")) {
    pushUniqueLine(lines, "✔️ Confira o regulamento;");
  }

  if (hasValue(data.observacoesExtras)) {
    trim(data.observacoesExtras)
      .split(/\n+/)
      .filter(hasValue)
      .forEach((line) => {
        pushUniqueLine(lines, `✔️ ${lineWithoutFinalPunctuation(line)};`);
      });
  }

  if (lines.length > 0) {
    const lastIndex = lines.length - 1;
    lines[lastIndex] = `${lines[lastIndex].replace(/[;.\s]+$/, "")}.`;
  }

  return lines;
}

export function generatePromocoesPontosStandardText(
  data: PromotionPointsData
): string {
  const bonusLines = buildBonusLines(data);
  const importantLines = buildImportantLines(data);
  const linkSection = hasValue(data.link)
    ? `\n\n🔗 Acesse e aproveite:\n${trim(data.link)}`
    : "";

  return [
    `🎉 ${trim(data.programa)} & ${trim(data.parceiro)}: ${headlinePoints(data)}! ✈️🔥`,
    validityLine(data),
    "📌 Bonificação:",
    bonusLines.join("\n"),
    couponSection(data),
    importantLines.length > 0 ? "⚠️ Importante:" : "",
    importantLines.join("\n"),
  ]
    .filter(Boolean)
    .join("\n\n")
    .concat(linkSection)
    .concat("\n\n🚀 Acumule pontos e troque por viagens, produtos e muito mais!");
}

export function validatePromotionPointsData(
  data: PromotionPointsData
): string | null {
  if (
    !hasValue(data.programa) ||
    !hasValue(data.parceiro) ||
    !hasValue(data.pontuacaoMaxima)
  ) {
    return "Preencha programa, parceiro e pontuação antes de gerar o texto.";
  }

  return null;
}
