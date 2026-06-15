import { EmissoesVipCalculations, EmissoesVipData } from "@/types/emissoesVip";
import {
  formatBRL,
  formatDecimalPtBR,
  formatNumberPtBR,
} from "@/lib/emissoes-vip/calculateQuote";

function formatMultiplier(percentual: number): string {
  return formatDecimalPtBR(1 + percentual / 100, 2);
}

function formatDivisor(value: number): string {
  return formatDecimalPtBR(value, 4);
}

export function generateEmissoesVipCalculationText(
  data: EmissoesVipData,
  calculations: EmissoesVipCalculations
): string {
  const azulLine =
    calculations.adicionalAzulAplicado > 0
      ? `\nAdicional Azul: + ${formatBRL(calculations.adicionalAzulAplicado)}\n`
      : "";

  return `Conferência dos cálculos:

Companhia: ${data.companhia || "-"}
Milhas identificadas: ${formatNumberPtBR(data.milhas)}
CPM aplicado: ${formatBRL(data.cpm)}
Taxa de embarque: ${formatBRL(data.taxa)}

Custo das milhas:
(${formatNumberPtBR(data.milhas)} × ${formatDecimalPtBR(data.cpm)}) / 1000 = ${formatBRL(calculations.custoMilhas)}

Subtotal:
${formatBRL(calculations.custoMilhas)} + ${formatBRL(data.taxa)} = ${formatBRL(calculations.subtotal)}

Com lucro de ${formatDecimalPtBR(data.lucroPercentual, 0)}%:
${formatBRL(calculations.subtotal)} × ${formatMultiplier(data.lucroPercentual)} = ${formatBRL(calculations.valorComLucro)}

Com taxa de maquininha:
${formatBRL(calculations.valorComLucro)} / ${formatDivisor(data.divisorMaquininha)} = ${formatBRL(calculations.valorComMaquininha)}
${azulLine}
Valor final arredondado:
${formatBRL(calculations.valorFinal)}`;
}
