"use client";

import {
  AlertTriangle,
  Bug,
  CheckCircle2,
  SearchX,
  Unplug,
} from "lucide-react";
import { ExtractionDebug, ExtractionFieldStatus } from "@/types/agent";

interface ExtractionDiagnosticsPanelProps {
  debug: ExtractionDebug | null;
}

const fieldOrder = [
  "programa",
  "parceiro",
  "pontuacao_maxima",
  "regras_pontuacao",
  "cupom_obrigatorio",
  "cupom",
  "validade_tipo",
  "data_inicio",
  "data_fim",
  "prazo_credito",
  "adultsCount",
  "childrenCount",
  "infantsCount",
  "passengers",
  "carryOnBags",
  "personalItems",
  "usedDiscountCoupon",
  "couponCode",
  "dePrice",
  "porPrice",
  "companhia",
  "origem",
  "destino",
  "data_ida",
  "data_volta",
  "aeroporto_origem_ida",
  "aeroporto_destino_ida",
  "horario_ida_saida",
  "horario_ida_chegada",
  "tipo_ida",
  "aeroporto_origem_volta",
  "aeroporto_destino_volta",
  "horario_volta_saida",
  "horario_volta_chegada",
  "tipo_volta",
  "milhas",
  "taxa",
];

const statusConfig: Record<
  ExtractionFieldStatus,
  {
    label: string;
    className: string;
    icon: typeof CheckCircle2;
  }
> = {
  found: {
    label: "Extraído",
    className: "border-emerald-400/30 bg-emerald-500/10 text-emerald-300",
    icon: CheckCircle2,
  },
  ocr_miss: {
    label: "Ausente no OCR",
    className: "border-slate-500/30 bg-slate-500/10 text-slate-300",
    icon: SearchX,
  },
  missed_by_parser: {
    label: "Perdido no parser",
    className: "border-amber-400/30 bg-amber-500/10 text-amber-300",
    icon: AlertTriangle,
  },
  frontend_mapping_miss: {
    label: "Não enviado ao formulário",
    className: "border-rose-400/30 bg-rose-500/10 text-rose-300",
    icon: Unplug,
  },
  low_confidence_ocr: {
    label: "OCR baixa confiança",
    className: "border-orange-400/30 bg-orange-500/10 text-orange-300",
    icon: AlertTriangle,
  },
  partial_ocr_candidate: {
    label: "Informacao parcial no OCR",
    className: "border-sky-400/30 bg-sky-500/10 text-sky-300",
    icon: AlertTriangle,
  },
};

function formatValue(value: unknown): string {
  if (value === null || value === undefined || value === "") {
    return "-";
  }

  if (typeof value === "number") {
    return Number.isInteger(value) ? String(value) : value.toFixed(2);
  }

  if (Array.isArray(value)) {
    return value
      .map((item) =>
        typeof item === "object" && item !== null
          ? Object.values(item).filter(Boolean).join(" ")
          : String(item)
      )
      .join("\n");
  }

  if (typeof value === "object") {
    return Object.values(value).filter(Boolean).join(" ");
  }

  return String(value);
}

function readableFieldName(field: string): string {
  return field
    .replace(/_/g, " ")
    .replace(/\b\w/g, (letter) => letter.toUpperCase());
}

function formatSources(debug: ExtractionDebug): string {
  const sources =
    debug.source_labels && debug.source_labels.length > 0
      ? debug.source_labels
      : debug.source_types;

  if (sources && sources.length > 0) {
    return sources.join(" + ");
  }

  return debug.source_type || "-";
}

export default function ExtractionDiagnosticsPanel({
  debug,
}: ExtractionDiagnosticsPanelProps) {
  if (!debug) {
    return null;
  }

  const trace = debug.field_trace || {};
  const fields = [
    ...fieldOrder.filter((field) => trace[field]),
    ...Object.keys(trace).filter((field) => !fieldOrder.includes(field)),
  ];
  const confidenceMean = debug.ocr_confidence_summary?.mean;
  const lowConfidenceCount =
    debug.ocr_confidence_summary?.low_confidence_tokens?.length || 0;
  const detectedEntity = debug.detected_program || debug.detected_airline || "-";
  const detectedEntityLabel = debug.detected_program
    ? "Programa detectado"
    : "Companhia detectada";
  const blockItems = debug.semantic_blocks && Object.keys(debug.semantic_blocks).length > 0
    ? Object.entries(debug.semantic_blocks)
    : debug.blocks?.rules || debug.blocks?.coupon
    ? [
        ["Resumo", debug.blocks?.summary],
        ["Regras", debug.blocks?.rules],
        ["Cupom", debug.blocks?.coupon],
      ]
    : [
        ["Resumo", debug.blocks?.summary],
        ["Ida", debug.blocks?.outbound],
        ["Volta", debug.blocks?.return],
      ];
  const regions = debug.regions || [];
  const parserDebugText = debug.parser_debug
    ? JSON.stringify(debug.parser_debug, null, 2)
    : "";
  const candidateDecisions = Object.entries(debug.candidate_decisions || {});

  return (
    <details className="group rounded-2xl border border-[#314158] bg-[#172338] p-4 shadow-[0_12px_35px_rgba(0,0,0,0.22)]">
      <summary className="flex cursor-pointer list-none items-center justify-between gap-3 text-sm font-bold text-slate-100">
        <span className="inline-flex items-center gap-2">
          <Bug className="h-4 w-4 text-[#38BDF8]" />
          Diagnóstico da extração
        </span>
        <span className="text-xs font-semibold text-[#93A4B8] group-open:hidden">
          Abrir
        </span>
      </summary>

      <div className="mt-4 space-y-5">
        <div className="grid grid-cols-1 gap-3 text-xs sm:grid-cols-3">
          <div className="rounded-xl border border-[#26364A] bg-[#1C2A40] p-3">
            <p className="font-semibold text-[#93A4B8]">{detectedEntityLabel}</p>
            <p className="mt-1 text-sm font-bold text-slate-100">
              {detectedEntity}
            </p>
          </div>
          <div className="rounded-xl border border-[#26364A] bg-[#1C2A40] p-3">
            <p className="font-semibold text-[#93A4B8]">Fontes</p>
            <p className="mt-1 text-sm font-bold text-slate-100">
              {formatSources(debug)}
            </p>
            <p className="mt-1 text-[11px] text-[#93A4B8]">
              Layout: {debug.detected_layout || "-"} · {debug.regional_strategy || "full_ocr"}
            </p>
            {debug.blocks_detected && debug.blocks_detected.length > 0 && (
              <p className="mt-1 text-[11px] text-[#93A4B8]">
                Blocos: {debug.blocks_detected.join(", ")}
              </p>
            )}
          </div>
          <div className="rounded-xl border border-[#26364A] bg-[#1C2A40] p-3">
            <p className="font-semibold text-[#93A4B8]">Confiança OCR</p>
            <p className="mt-1 text-sm font-bold text-slate-100">
              {confidenceMean === null || confidenceMean === undefined
                ? "-"
                : `${confidenceMean.toFixed(1)}%`}
            </p>
            <p className="mt-1 text-[11px] text-[#93A4B8]">
              Score geral:{" "}
              {debug.confidence_score === undefined
                ? "-"
                : `${debug.confidence_score}%`}{" "}
              · {lowConfidenceCount} tokens com baixa confiança
            </p>
          </div>
        </div>

        {regions.length > 0 && (
          <div className="overflow-x-auto rounded-xl border border-[#314158]">
            <table className="min-w-[900px] divide-y divide-[#26364A] text-left text-xs">
              <thead className="bg-[#0B1628] text-[#C7D2E1]">
                <tr>
                  <th className="px-3 py-2 font-bold">Região</th>
                  <th className="px-3 py-2 font-bold">Arquivo</th>
                  <th className="px-3 py-2 font-bold">Tipo</th>
                  <th className="px-3 py-2 font-bold">Confiança</th>
                  <th className="px-3 py-2 font-bold">Texto OCR regional</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-[#26364A] bg-[#111C2E]">
                {regions.map((region, index) => (
                  <tr className="transition-colors hover:bg-[#172338]" key={`${region.filename}-${region.name}-${index}`}>
                    <td className="px-3 py-2 font-semibold text-slate-100">
                      {region.name || "-"}
                    </td>
                    <td className="px-3 py-2 text-[#C7D2E1]">
                      {region.filename || "-"}
                    </td>
                    <td className="px-3 py-2 text-[#C7D2E1]">
                      {region.kind || "-"}
                    </td>
                    <td className="px-3 py-2 text-[#C7D2E1]">
                      {region.confidence === null || region.confidence === undefined
                        ? "-"
                        : `${region.confidence.toFixed(1)}%`}
                    </td>
                    <td className="max-w-[420px] px-3 py-2 text-[#93A4B8]">
                      <span className="line-clamp-3">
                        {region.text || `${region.chars || 0} caracteres`}
                      </span>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}

        <div className="overflow-x-auto rounded-xl border border-[#314158]">
          <table className="min-w-[1040px] divide-y divide-[#26364A] text-left text-xs">
            <thead className="bg-[#0B1628] text-[#C7D2E1]">
              <tr>
                <th className="px-3 py-2 font-bold">Campo</th>
                <th className="px-3 py-2 font-bold">Status</th>
                <th className="px-3 py-2 font-bold">Valor</th>
                <th className="px-3 py-2 font-bold">Origem</th>
                <th className="px-3 py-2 font-bold">Trecho encontrado</th>
                <th className="px-3 py-2 font-bold">EstratÃ©gia / motivo</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-[#26364A] bg-[#111C2E]">
              {fields.map((field) => {
                const item = trace[field];
                const config = statusConfig[item.status] || statusConfig.ocr_miss;
                const Icon = config.icon;
                const evidence = item.matched_text || item.candidate_text || "-";
                const normalizationNote = item.normalization?.raw
                  ? ` Normalizado: ${item.normalization.raw} -> ${item.normalization.normalized || "-"}`
                  : "";
                const traceNote = `${
                  item.failure_reason || item.attempted_strategy || "-"
                }${normalizationNote}`;

                return (
                  <tr className="transition-colors hover:bg-[#172338]" key={field}>
                    <td className="px-3 py-2 font-semibold text-slate-100">
                      {item.label || readableFieldName(field)}
                    </td>
                    <td className="px-3 py-2">
                      <span
                        className={`inline-flex items-center gap-1 rounded-full border px-2 py-1 font-semibold ${config.className}`}
                      >
                        <Icon className="h-3.5 w-3.5" />
                        {config.label}
                      </span>
                    </td>
                    <td className="px-3 py-2 text-[#C7D2E1]">
                      {formatValue(item.value)}
                    </td>
                    <td className="px-3 py-2 text-[#C7D2E1]">
                      {item.source_block || item.source_label || item.source_type || "-"}
                    </td>
                    <td className="max-w-[360px] px-3 py-2 text-[#93A4B8]">
                      <span className="line-clamp-3">{evidence}</span>
                    </td>
                    <td className="max-w-[300px] px-3 py-2 text-[#93A4B8]">
                      <span className="line-clamp-3">{traceNote}</span>
                    </td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>

        {candidateDecisions.length > 0 && (
          <div className="overflow-x-auto rounded-xl border border-[#314158]">
            <table className="min-w-[900px] divide-y divide-[#26364A] text-left text-xs">
              <thead className="bg-[#0B1628] text-[#C7D2E1]">
                <tr>
                  <th className="px-3 py-2 font-bold">Campo</th>
                  <th className="px-3 py-2 font-bold">Candidato vencedor</th>
                  <th className="px-3 py-2 font-bold">Bloco</th>
                  <th className="px-3 py-2 font-bold">Motivo</th>
                  <th className="px-3 py-2 font-bold">Descartados</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-[#26364A] bg-[#111C2E]">
                {candidateDecisions.map(([field, decision]) => (
                  <tr className="transition-colors hover:bg-[#172338]" key={field}>
                    <td className="px-3 py-2 font-semibold text-slate-100">
                      {readableFieldName(field)}
                    </td>
                    <td className="px-3 py-2 text-[#C7D2E1]">
                      {formatValue(decision.winner?.value)}
                    </td>
                    <td className="px-3 py-2 text-[#C7D2E1]">
                      {decision.winner?.sourceBlock || decision.winner?.source || "-"}
                    </td>
                    <td className="max-w-[380px] px-3 py-2 text-[#93A4B8]">
                      <span className="line-clamp-3">{decision.choiceReason || "-"}</span>
                    </td>
                    <td className="px-3 py-2 text-[#C7D2E1]">
                      {decision.discarded?.length || 0}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}

        {debug.validations && debug.validations.length > 0 && (
          <div className="rounded-xl border border-[#314158] bg-[#1C2A40] p-3">
            <p className="text-xs font-bold text-slate-100">Validacoes logicas</p>
            <p className="mt-2 whitespace-pre-line text-xs text-[#93A4B8]">
              {debug.validations.join("\n")}
            </p>
          </div>
        )}

        <div className="grid grid-cols-1 gap-3 lg:grid-cols-3">
          {blockItems.map(([label, value]) => (
            <div className="rounded-xl border border-[#26364A] bg-[#1C2A40] p-3" key={label}>
              <p className="text-xs font-bold text-slate-100">{label}</p>
              <textarea
                className="mt-2 h-28 w-full resize-none rounded-lg border border-[#314158] bg-[#0D1728] p-2 text-xs text-[#DCE7F5] focus:outline-none"
                readOnly
                value={value || ""}
              />
            </div>
          ))}
        </div>

        {parserDebugText && (
          <div>
            <p className="text-xs font-bold text-slate-100">
              Debug do parser
            </p>
            <textarea
              className="mt-2 h-40 w-full resize-none rounded-xl border border-[#314158] bg-[#0D1728] p-3 font-mono text-xs text-[#DCE7F5] focus:outline-none"
              readOnly
              value={parserDebugText}
            />
          </div>
        )}

        <div className="grid grid-cols-1 gap-3 lg:grid-cols-2">
          <div>
            <p className="text-xs font-bold text-slate-100">Texto OCR bruto</p>
            <textarea
              className="mt-2 h-44 w-full resize-none rounded-xl border border-[#314158] bg-[#0D1728] p-3 text-xs text-[#DCE7F5] focus:outline-none"
              readOnly
              value={debug.raw_text_original || ""}
            />
          </div>
          <div>
            <p className="text-xs font-bold text-slate-100">Texto normalizado</p>
            <textarea
              className="mt-2 h-44 w-full resize-none rounded-xl border border-[#314158] bg-[#0D1728] p-3 text-xs text-[#DCE7F5] focus:outline-none"
              readOnly
              value={debug.normalized_text || ""}
            />
          </div>
        </div>
      </div>
    </details>
  );
}
