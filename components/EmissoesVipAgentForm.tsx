"use client";

import { useMemo, useState } from "react";
import { RotateCcw, Sparkles, Wand2 } from "lucide-react";
import { AgentConfig, ExtractResponse, ExtractionDebug } from "@/types/agent";
import {
  AIRLINE_LABELS,
  DEFAULT_CPM_BY_AIRLINE,
  AirlineMilesSelection,
  EmissoesVipExtractedData,
  createEmptyEmissoesVipData,
  isAirlineMilesMode,
  mergeEmissoesVipExtraction,
} from "@/types/emissoesVip";
import {
  calculateEmissoesVipQuote,
  shouldAllowInstallments,
  shouldApplyAzulAdditional,
} from "@/lib/emissoes-vip/calculateQuote";
import { generateEmissoesVipCalculationText } from "@/lib/templates/emissoesVipCalculationTemplate";
import {
  generateEmissoesVipOfferText,
  validateEmissoesVipData,
} from "@/lib/templates/emissoesVipOfferTemplate";
import { validateFile } from "@/lib/validators";
import ErrorMessage from "./ErrorMessage";
import FileUpload from "./FileUpload";
import EmissoesVipCalculationPanel from "./EmissoesVipCalculationPanel";
import ExtractionDiagnosticsPanel from "./ExtractionDiagnosticsPanel";
import EmissoesVipForm from "./EmissoesVipForm";
import EmissoesVipResultPanel from "./EmissoesVipResultPanel";
import HybridTextInput from "./shared/HybridTextInput";

interface EmissoesVipAgentFormProps {
  agent: AgentConfig;
}

type RawTextItem = {
  filename: string;
  content_type?: string;
  raw_text: string;
  source_type: string;
};

type ManualFlags = {
  azul: boolean;
  parcelamento: boolean;
};

const airlineSelectorOptions: Array<{
  value: AirlineMilesSelection;
  label: string;
}> = [
  { value: "AUTO", label: "Auto" },
  { value: "LATAM", label: AIRLINE_LABELS.LATAM },
  { value: "AZUL", label: AIRLINE_LABELS.AZUL },
  { value: "SMILES_GOL", label: AIRLINE_LABELS.SMILES_GOL },
];

const backendToFrontendField: Record<string, keyof ReturnType<typeof createEmptyEmissoesVipData>> = {
  companhia: "companhia",
  origem: "origem",
  destino: "destino",
  cidade_destino: "cidadeDestino",
  data_ida: "dataIda",
  data_volta: "dataVolta",
  aeroporto_origem_ida: "aeroportoOrigemIda",
  aeroporto_destino_ida: "aeroportoDestinoIda",
  horario_ida_saida: "horarioIdaSaida",
  horario_ida_chegada: "horarioIdaChegada",
  tipo_ida: "tipoIda",
  aeroporto_origem_volta: "aeroportoOrigemVolta",
  aeroporto_destino_volta: "aeroportoDestinoVolta",
  horario_volta_saida: "horarioVoltaSaida",
  horario_volta_chegada: "horarioVoltaChegada",
  tipo_volta: "tipoVolta",
  trip_type: "tripType",
  milhas: "milhas",
  taxa: "taxa",
  cpm: "cpm",
};

async function fetchWithTimeout(
  url: string,
  options: RequestInit,
  timeoutMs = 65000
) {
  const controller = new AbortController();
  const timeout = setTimeout(() => controller.abort(), timeoutMs);

  try {
    return await fetch(url, {
      ...options,
      signal: controller.signal,
    });
  } finally {
    clearTimeout(timeout);
  }
}

function applyAutomaticFlags(
  nextData: ReturnType<typeof createEmptyEmissoesVipData>,
  manualFlags: ManualFlags
) {
  return {
    ...nextData,
    aplicarAdicionalAzul: manualFlags.azul
      ? nextData.aplicarAdicionalAzul
      : shouldApplyAzulAdditional(nextData),
    parcelamentoPermitido: manualFlags.parcelamento
      ? nextData.parcelamentoPermitido
      : shouldAllowInstallments(nextData),
  };
}

function hasDiagnosticValue(value: unknown) {
  return value !== undefined && value !== null && value !== "" && value !== 0;
}

function getExtractedFieldValue(
  extracted: EmissoesVipExtractedData,
  backendField: string
) {
  const frontendField = backendToFrontendField[backendField];
  const extractedRecord = extracted as Record<string, unknown>;

  return (
    extractedRecord[backendField] ??
    (frontendField ? extractedRecord[frontendField] : undefined)
  );
}

function applyFrontendDiagnostics(
  debug: ExtractionDebug | undefined,
  extracted: EmissoesVipExtractedData,
  frontendData: ReturnType<typeof createEmptyEmissoesVipData>
): ExtractionDebug | null {
  if (!debug) {
    return null;
  }

  const fieldTrace = debug.field_trace || {};
  const nextFieldTrace = Object.fromEntries(
    Object.entries(fieldTrace).map(([backendField, trace]) => {
      const frontendField = backendToFrontendField[backendField];
      const backendValue =
        getExtractedFieldValue(extracted, backendField) ?? trace.value;
      const frontendValue = frontendField ? frontendData[frontendField] : undefined;
      const backendReturned = hasDiagnosticValue(backendValue);
      const frontendReceived = hasDiagnosticValue(frontendValue);

      if (backendReturned && !frontendReceived) {
        return [
          backendField,
          {
            ...trace,
            status: "frontend_mapping_miss" as const,
            error_type: "FRONTEND_MAPPING_MISS",
            frontend_received: false,
          },
        ];
      }

      return [
        backendField,
        {
          ...trace,
          frontend_received: frontendReceived,
        },
      ];
    })
  );

  return {
    ...debug,
    field_trace: nextFieldTrace,
  };
}

export default function EmissoesVipAgentForm({
  agent,
}: EmissoesVipAgentFormProps) {
  const [selectedAirline, setSelectedAirline] =
    useState<AirlineMilesSelection>("AUTO");
  const [data, setData] = useState(createEmptyEmissoesVipData());
  const [message, setMessage] = useState("");
  const [files, setFiles] = useState<File[]>([]);
  const [fileError, setFileError] = useState<string | undefined>();
  const [rawText, setRawText] = useState("");
  const [rawTextItems, setRawTextItems] = useState<RawTextItem[]>([]);
  const [diagnosticsDebug, setDiagnosticsDebug] =
    useState<ExtractionDebug | null>(null);
  const [warning, setWarning] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [isExtracting, setIsExtracting] = useState(false);
  const [hasGeneratedOffer, setHasGeneratedOffer] = useState(false);
  const [manualFlags, setManualFlags] = useState({
    azul: false,
    parcelamento: false,
  });

  const calculations = useMemo(() => calculateEmissoesVipQuote(data), [data]);

  const calculationText = useMemo(
    () => generateEmissoesVipCalculationText(data, calculations),
    [calculations, data]
  );

  const offerText = useMemo(
    () => generateEmissoesVipOfferText(data, calculations),
    [calculations, data]
  );

  const handleFilesChange = (newFiles: File[]) => {
    setFileError(undefined);

    for (const newFile of newFiles) {
      const validation = validateFile(newFile);

      if (!validation.valid) {
        setFileError(validation.error);
        return;
      }

      if (!agent.allowedFileTypes.includes(newFile.type)) {
        setFileError(
          "Tipo de arquivo não suportado. Envie JPG, PNG, WEBP ou PDF."
        );
        return;
      }
    }

    setFiles(newFiles);
    setRawText("");
    setRawTextItems([]);
    setDiagnosticsDebug(null);
    setWarning(null);
    setError(null);
    setHasGeneratedOffer(false);
  };

  const handleFilesAddedFromText = (incomingFiles: File[]) => {
    handleFilesChange([...files, ...incomingFiles]);
  };

  const handleAirlineSelection = (selection: AirlineMilesSelection) => {
    setSelectedAirline(selection);
    setHasGeneratedOffer(false);

    if (selection !== "AUTO") {
      setData((current) => ({
        ...applyAutomaticFlags(
          {
            ...current,
            companhia: selection,
            cpm: DEFAULT_CPM_BY_AIRLINE[selection],
          },
          manualFlags
        ),
      }));
    }
  };

  const handleClear = () => {
    setSelectedAirline("AUTO");
    setData(createEmptyEmissoesVipData());
    setMessage("");
    setFiles([]);
    setFileError(undefined);
    setRawText("");
    setRawTextItems([]);
    setDiagnosticsDebug(null);
    setWarning(null);
    setError(null);
    setIsExtracting(false);
    setHasGeneratedOffer(false);
    setManualFlags({ azul: false, parcelamento: false });
  };

  const handleExtract = async () => {
    try {
      setIsExtracting(true);
      setError(null);
      setWarning(null);
      setDiagnosticsDebug(null);
      setHasGeneratedOffer(false);

      const manualText = message.trim();

      if (files.length === 0 && !manualText) {
        throw new Error("Envie um arquivo ou cole o texto da cotação.");
      }

      const formData = new FormData();
      formData.append("agent_id", agent.id);
      formData.append("message", manualText);
      formData.append("text", manualText);
      formData.append("raw_text_input", manualText);
      formData.append("debug", "true");

      for (const selectedFile of files) {
        formData.append("files", selectedFile);
      }

      if (files.length === 1) {
        formData.append("file", files[0]);
      }

      if (selectedAirline !== "AUTO") {
        formData.append("airline_mode", selectedAirline);
        formData.append("mode", selectedAirline);
      }

      const response = await fetchWithTimeout("/api/extract", {
        method: "POST",
        body: formData,
      });
      const result = (await response.json()) as ExtractResponse;

      if (!response.ok || !result.success) {
        throw new Error(result.error || "Não foi possível extrair os dados.");
      }

      const extractedText = result.rawText || result.raw_text || "";
      const extractedTextItems = result.rawTexts || result.raw_texts || [];
      const extracted = (result.data || {}) as EmissoesVipExtractedData;
      const merged = mergeEmissoesVipExtraction(data, extracted);
      const forcedCompany =
        selectedAirline !== "AUTO" ? selectedAirline : merged.companhia;
      const companhia =
        forcedCompany && isAirlineMilesMode(forcedCompany)
          ? forcedCompany
          : merged.companhia;
      const cpm =
        merged.cpm > 0
          ? merged.cpm
          : companhia
            ? DEFAULT_CPM_BY_AIRLINE[companhia]
            : merged.cpm;
      const nextData = applyAutomaticFlags(
        {
          ...merged,
          companhia,
          cpm,
          cidadeDestino: merged.cidadeDestino || merged.destino,
        },
        manualFlags
      );

      setRawText(extractedText);
      setRawTextItems(extractedTextItems);
      setData(nextData);
      setDiagnosticsDebug(
        applyFrontendDiagnostics(result.debug, extracted, nextData)
      );

      if (selectedAirline === "AUTO" && extracted.companhia) {
        setSelectedAirline(extracted.companhia);
      }

      setWarning(
        result.warning || "Revise os dados extraídos antes de gerar a oferta."
      );
    } catch (err) {
      setError(
        err instanceof Error ? err.message : "Erro inesperado ao extrair os dados."
      );
    } finally {
      setIsExtracting(false);
    }
  };

  const handleGenerate = () => {
    const validationError = validateEmissoesVipData(data);

    if (validationError) {
      setError(validationError);
      setHasGeneratedOffer(false);
      return;
    }

    setError(null);
    setHasGeneratedOffer(true);
  };

  const canExtract = files.length > 0 || message.trim().length > 0;

  return (
    <div className="animate-fade-in space-y-8">
      <div className="space-y-2">
        <h2 className="text-2xl font-bold text-[#38BDF8]">{agent.title}</h2>
        <p className="text-sm leading-relaxed text-[#C7D2E1]">
          {agent.description}
        </p>
      </div>

      <div className="grid grid-cols-1 items-start gap-6 xl:grid-cols-[minmax(0,1fr)_520px]">
        <div className="min-w-0 space-y-6">
          <div className="space-y-6 rounded-3xl border border-[#314158] bg-[#172338]/95 p-6 shadow-[0_18px_45px_rgba(0,0,0,0.28)] backdrop-blur-sm md:p-8">
            <div className="space-y-2">
              <label className="block text-sm font-semibold text-[#C7D2E1]">
                Companhia
              </label>
              <div className="grid grid-cols-2 gap-2 sm:grid-cols-4">
                {airlineSelectorOptions.map((option) => {
                  const isSelected = selectedAirline === option.value;

                  return (
                    <button
                      className={`rounded-xl border px-3 py-2.5 text-sm font-bold transition-all duration-300 ${
                        isSelected
                          ? "border-[#2EA7F0] bg-[#123A68] text-white shadow-lg shadow-[#38BDF8]/15"
                          : "border-[#26364A] bg-[#0F1A2C] text-[#C7D2E1] hover:border-[#38BDF8]/60 hover:bg-[#172338]"
                      }`}
                      key={option.value}
                      onClick={() => handleAirlineSelection(option.value)}
                      type="button"
                    >
                      {option.label}
                    </button>
                  );
                })}
              </div>
            </div>

            <FileUpload
              allowedFileTypes={agent.allowedFileTypes}
              error={fileError}
              files={files}
              label={agent.uploadLabel}
              multiple
              onFilesChange={handleFilesChange}
            />

            <HybridTextInput
              onChange={setMessage}
              onFilesAdded={handleFilesAddedFromText}
              rows={4}
              value={message}
            />

            <div className="flex flex-col gap-3 sm:flex-row">
              <button
                className={`inline-flex flex-1 items-center justify-center gap-2 rounded-2xl px-6 py-3.5 text-sm font-bold transition-all duration-300 ease-out ${
                  isExtracting
                    || !canExtract
                    ? "cursor-not-allowed bg-[#0EA5E9]/60 text-white/70"
                    : "bg-[#0EA5E9] text-white hover:scale-[1.01] hover:bg-[#38BDF8] hover:shadow-xl hover:shadow-[#38BDF8]/20 active:scale-[0.99]"
                }`}
                disabled={isExtracting || !canExtract}
                onClick={handleExtract}
                title={!canExtract ? "Envie um arquivo ou cole o texto da cotação." : undefined}
                type="button"
              >
                {isExtracting ? (
                  <>
                    <Sparkles className="h-5 w-5 animate-spin" />
                    Extraindo dados...
                  </>
                ) : (
                  <>
                    <Wand2 className="h-5 w-5" />
                    {agent.extractButtonLabel}
                  </>
                )}
              </button>
              <button
                className="inline-flex items-center justify-center gap-2 rounded-2xl border border-[#314158] bg-[#172338] px-6 py-3.5 text-sm font-semibold text-slate-100 transition-all duration-300 hover:border-[#38BDF8]/60 hover:bg-[#22324D] active:scale-[0.98]"
                disabled={isExtracting}
                onClick={handleClear}
                type="button"
              >
                <RotateCcw className="h-4 w-4" />
                Limpar
              </button>
            </div>
          </div>

          {warning && (
            <div className="animate-fade-in rounded-2xl border border-amber-400/30 bg-amber-500/10 p-4 text-sm font-medium leading-relaxed text-amber-300">
              {warning}
            </div>
          )}

          <ExtractionDiagnosticsPanel debug={diagnosticsDebug} />

          {(rawText || rawTextItems.length > 0) && (
            <details className="group">
              <summary className="cursor-pointer text-xs text-[#93A4B8] transition-colors hover:text-[#38BDF8]">
                Texto extraído {rawTextItems.length > 1 ? "dos arquivos" : "do arquivo"}
              </summary>
              {rawText && (
                <textarea
                  className="mt-2 w-full resize-none rounded-xl border border-[#314158] bg-[#0D1728] p-3 text-xs text-[#DCE7F5] focus:outline-none"
                  readOnly
                  rows={6}
                  value={rawText}
                />
              )}
              {rawTextItems.length > 0 && (
                <div className="mt-2 space-y-2">
                  {rawTextItems.map((item, index) => (
                    <details
                      className="rounded-xl border border-[#314158] bg-[#111C2E] p-3"
                      key={`${item.filename}-${index}`}
                    >
                      <summary className="cursor-pointer text-xs font-semibold text-[#C7D2E1]">
                        Arquivo {index + 1}: {item.filename} [{item.source_type}]
                      </summary>
                      <textarea
                        className="mt-2 w-full resize-none rounded-lg border border-[#314158] bg-[#0D1728] p-3 text-xs text-[#DCE7F5] focus:outline-none"
                        readOnly
                        rows={4}
                        value={item.raw_text}
                      />
                    </details>
                  ))}
                </div>
              )}
            </details>
          )}

          <EmissoesVipForm
            data={data}
            onChange={(nextData, options) => {
              const nextManualFlags = options?.manualFlag
                ? { ...manualFlags, [options.manualFlag]: true }
                : manualFlags;

              if (options?.manualFlag) {
                setManualFlags(nextManualFlags);
              }

              setData(applyAutomaticFlags(nextData, nextManualFlags));
              setHasGeneratedOffer(false);
            }}
          />

          {error && <ErrorMessage error={error} />}

          <div className="flex flex-col gap-3 sm:flex-row">
            <button
              className="inline-flex flex-1 items-center justify-center gap-2 rounded-2xl bg-gradient-to-r from-[#16A34A] to-[#15803d] px-6 py-3.5 text-sm font-bold text-white transition-all duration-300 ease-out hover:scale-[1.01] hover:shadow-xl hover:shadow-[#16A34A]/25 active:scale-[0.99]"
              onClick={handleGenerate}
              type="button"
            >
              <Sparkles className="h-5 w-5" />
              {agent.generateButtonLabel}
            </button>
            <button
              className="inline-flex items-center justify-center gap-2 rounded-2xl border border-[#314158] bg-[#172338] px-6 py-3.5 text-sm font-semibold text-slate-100 transition-all duration-300 hover:border-[#38BDF8]/60 hover:bg-[#22324D] active:scale-[0.98]"
              onClick={handleClear}
              type="button"
            >
              <RotateCcw className="h-4 w-4" />
              Limpar
            </button>
          </div>
        </div>

        <aside className="min-w-0 space-y-4 xl:sticky xl:top-6">
          <EmissoesVipCalculationPanel
            calculations={calculations}
            data={data}
          />
          <EmissoesVipResultPanel
            calculationText={calculationText}
            hasGeneratedOffer={hasGeneratedOffer}
            offerText={offerText}
          />
        </aside>
      </div>
    </div>
  );
}
