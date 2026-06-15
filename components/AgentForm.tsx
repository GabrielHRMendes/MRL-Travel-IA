"use client";

import { useMemo, useState } from "react";
import { AgentConfig, ExtractResponse, ExtractionDebug } from "@/types/agent";
import {
  BudgetData,
  BudgetMode,
  createEmptyBudgetData,
} from "@/types/budget";
import type { IncludedItem, IncludedItemKey } from "@/types/proposal";
import { CheckinData } from "@/types/checkin";
import { HotelDoData, createEmptyHotelDoData } from "@/types/hotelDo";
import { getEmptyCheckinData } from "@/lib/defaults";
import { normalizeCurrencyValue, type CurrencyValue } from "@/lib/currency";
import {
  generateBudgetMessage,
  validateBudgetData,
} from "@/lib/templates/budgetTemplate";
import {
  mapBudgetToVisualProposal,
  mapHotelDoToVisualProposal,
  validateBudgetForVisualProposal,
  validateHotelDoForVisualProposal,
} from "@/lib/proposal/proposalMapper";
import {
  createIncludedItemsForBudget,
  createIncludedItemsForHotelDo,
  defaultIncludedItems,
  syncIncludedItemsWithBudgetData,
  syncIncludedItemsWithHotelDoData,
} from "@/lib/proposal/includedItems";
import { generateCheckinMessage } from "@/lib/templates/checkinTemplate";
import {
  generateHotelDoMessage,
  validateHotelDoData,
} from "@/lib/templates/hotelDoTemplate";
import { validateCheckinData, validateFile } from "@/lib/validators";
import ModeSelector from "./ModeSelector";
import FileUpload from "./FileUpload";
import BudgetFieldsForm from "./BudgetFieldsForm";
import CheckinFieldsForm from "./CheckinFieldsForm";
import HotelDoFieldsForm from "./HotelDoFieldsForm";
import EmissoesVipAgentForm from "./EmissoesVipAgentForm";
import IddasAgentForm from "./IddasAgentForm";
import PromocoesPontosAgentForm from "./PromocoesPontosAgentForm";
import ResultBox from "./ResultBox";
import ErrorMessage from "./ErrorMessage";
import ExtractionDiagnosticsPanel from "./ExtractionDiagnosticsPanel";
import HybridTextInput from "./shared/HybridTextInput";
import IncludedItemsSelector from "./proposal/IncludedItemsSelector";
import VisualProposal from "./proposal/VisualProposal";

interface AgentFormProps {
  agent: AgentConfig;
}

type Step = "upload" | "review" | "result";
type RawTextItem = {
  filename: string;
  content_type?: string;
  raw_text: string;
  source_type: string;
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

function hasAnyData(data: Record<string, unknown>): boolean {
  for (const value of Object.values(data)) {
    if (typeof value === "string" && value.trim() !== "") return true;
    if (typeof value === "number" && value > 0) return true;
    if (typeof value === "boolean" && value) return true;
    if (typeof value === "object" && value !== null) {
      if (hasAnyData(value as Record<string, unknown>)) return true;
    }
  }

  return false;
}

function getDefaultBudgetMode(mode?: string): BudgetMode {
  return mode === "GRUPO" ? "GRUPO" : "ORÇAMENTO";
}

function normalizeExtractedCurrency(value: CurrencyValue) {
  const parsed = normalizeCurrencyValue(value);
  return parsed ?? value ?? "";
}

export default function AgentForm({ agent }: AgentFormProps) {
  const isBudget = agent.id === "orcamento_viagem_whatsapp";
  const isCheckin = agent.id === "checkin_mrl";
  const isHotelDo = agent.id === "hotel_do";
  const isEmissoesVip = agent.id === "especialista_emissoes_vip";
  const isPromocoesPontos = agent.id === "editor_promocoes_pontos";
  const isIddas = agent.id === "importar_bilhete_iddas";
  const supportsVisualProposal = isBudget || isHotelDo;

  const [selectedMode, setSelectedMode] = useState<string | undefined>(
    agent.modes && agent.modes.length > 0 ? agent.modes[0] : undefined
  );
  const [message, setMessage] = useState("");
  const [files, setFiles] = useState<File[]>([]);
  const [fileError, setFileError] = useState<string | undefined>();
  const [step, setStep] = useState<Step>("upload");
  const [isExtracting, setIsExtracting] = useState(false);
  const [isGenerating, setIsGenerating] = useState(false);
  const [warning, setWarning] = useState<string | null>(null);
  const [budgetData, setBudgetData] = useState<BudgetData>(
    createEmptyBudgetData(getDefaultBudgetMode(agent.modes?.[0]))
  );
  const [checkinData, setCheckinData] = useState<CheckinData>(
    getEmptyCheckinData()
  );
  const [hotelDoData, setHotelDoData] = useState<HotelDoData>(
    createEmptyHotelDoData()
  );
  const [rawText, setRawText] = useState("");
  const [rawTextItems, setRawTextItems] = useState<RawTextItem[]>([]);
  const [diagnosticsDebug, setDiagnosticsDebug] =
    useState<ExtractionDebug | null>(null);
  const [output, setOutput] = useState("");
  const [includedItems, setIncludedItems] = useState<IncludedItem[]>(
    defaultIncludedItems.map((item) => ({ ...item }))
  );
  const [manualIncludedKeys, setManualIncludedKeys] = useState<
    IncludedItemKey[]
  >([]);
  const [isVisualProposalEnabled, setIsVisualProposalEnabled] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const visualProposalData = useMemo(() => {
    if (!isVisualProposalEnabled) {
      return null;
    }

    if (isBudget) {
      return mapBudgetToVisualProposal(budgetData, includedItems);
    }

    if (isHotelDo) {
      return mapHotelDoToVisualProposal(hotelDoData, includedItems);
    }

    return null;
  }, [
    budgetData,
    hotelDoData,
    includedItems,
    isBudget,
    isHotelDo,
    isVisualProposalEnabled,
  ]);

  const handleIncludedItemsChange = (nextItems: IncludedItem[]) => {
    setManualIncludedKeys((currentKeys) => {
      const changedKeys = nextItems
        .filter((nextItem) => {
          const currentItem = includedItems.find(
            (item) => item.key === nextItem.key
          );

          return currentItem && currentItem.enabled !== nextItem.enabled;
        })
        .map((item) => item.key);

      return Array.from(new Set([...currentKeys, ...changedKeys]));
    });

    setIncludedItems(nextItems);
  };

  const handleBudgetDataChange = (nextData: BudgetData) => {
    if (nextData.usedDiscountCoupon !== budgetData.usedDiscountCoupon) {
      setDiagnosticsDebug((currentDebug) => {
        if (!currentDebug) return currentDebug;

        return {
          ...currentDebug,
          field_trace: {
            ...currentDebug.field_trace,
            usedDiscountCoupon: {
              label: "Cupom usado",
              status: "found",
              value: nextData.usedDiscountCoupon,
              matched_text: "",
              source_type: "manual_input",
              source_label: "Edição manual",
              raw_present: false,
              parser_found: true,
              frontend_received: true,
              attempted_strategy: nextData.usedDiscountCoupon
                ? "Marcado manualmente pelo usuário."
                : "Desmarcado manualmente pelo usuário.",
              failure_reason: "",
            },
          },
        };
      });
    }

    setBudgetData(nextData);
    setIncludedItems((currentItems) =>
      syncIncludedItemsWithBudgetData(
        currentItems,
        nextData,
        manualIncludedKeys
      )
    );
  };

  const handleHotelDoDataChange = (nextData: HotelDoData) => {
    setHotelDoData(nextData);
    setIncludedItems((currentItems) =>
      syncIncludedItemsWithHotelDoData(
        currentItems,
        nextData,
        manualIncludedKeys
      )
    );
  };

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
          "Tipo de arquivo nao suportado. Envie JPG, PNG, WEBP ou PDF."
        );
        return;
      }
    }

    setFiles(newFiles);
    setStep("upload");
    setOutput("");
    setIsVisualProposalEnabled(false);
    setManualIncludedKeys([]);
    if (isHotelDo) {
      setIncludedItems(createIncludedItemsForHotelDo(createEmptyHotelDoData()));
    } else if (isBudget) {
      setIncludedItems(
        createIncludedItemsForBudget(
          createEmptyBudgetData(getDefaultBudgetMode(selectedMode))
        )
      );
    } else {
      setIncludedItems(defaultIncludedItems.map((item) => ({ ...item })));
    }
    setWarning(null);
    setError(null);
    setRawText("");
    setRawTextItems([]);
    setDiagnosticsDebug(null);
  };

  const handleFilesAddedFromText = (incomingFiles: File[]) => {
    handleFilesChange([...files, ...incomingFiles]);
  };

  const handleClear = () => {
    setFiles([]);
    setMessage("");
    setOutput("");
    setError(null);
    setFileError(undefined);
    setStep("upload");
    setRawText("");
    setRawTextItems([]);
    setDiagnosticsDebug(null);
    setWarning(null);
    setIsVisualProposalEnabled(false);
    setManualIncludedKeys([]);
    setIsExtracting(false);
    setIsGenerating(false);
    const emptyBudget = createEmptyBudgetData(getDefaultBudgetMode(selectedMode));
    setBudgetData(emptyBudget);
    setIncludedItems(
      isHotelDo
        ? createIncludedItemsForHotelDo(createEmptyHotelDoData())
        : createIncludedItemsForBudget(emptyBudget)
    );
    setCheckinData(getEmptyCheckinData());
    setHotelDoData(createEmptyHotelDoData());
  };

  const handleExtract = async () => {
    try {
      setIsExtracting(true);
      setError(null);
      setWarning(null);
      setOutput("");
      setIsVisualProposalEnabled(false);
      setManualIncludedKeys([]);
      setDiagnosticsDebug(null);

      const hasFiles = files.length > 0;
      const manualText = message.trim();

      if (!hasFiles && !manualText) {
        throw new Error("Envie um arquivo ou cole o texto da cotação.");
      }

      if (isBudget && agent.hasModeSelector && !selectedMode) {
        throw new Error("Selecione o tipo de atendimento.");
      }

      const formData = new FormData();
      formData.append("agent_id", agent.id);
      formData.append("message", manualText);
      formData.append("text", manualText);
      formData.append("raw_text_input", manualText);

      for (const selectedFile of files) {
        formData.append("files", selectedFile);
      }

      if (files.length === 1) {
        formData.append("file", files[0]);
      }

      if (selectedMode) {
        formData.append("mode", selectedMode);
      }

      const response = await fetchWithTimeout("/api/extract", {
        method: "POST",
        body: formData,
      });
      const result = (await response.json()) as ExtractResponse;

      if (!response.ok || !result.success) {
        throw new Error(result.error || "Nao foi possivel extrair os dados.");
      }

      const extractedText = result.rawText || result.raw_text || "";
      const extractedTextItems = result.rawTexts || result.raw_texts || [];

      const dataObj = (result.data || {}) as Record<string, unknown>;
      setRawText(extractedText);
      setRawTextItems(extractedTextItems);
      setDiagnosticsDebug(supportsVisualProposal ? result.debug || null : null);

      if (isBudget) {
        const mode = getDefaultBudgetMode(selectedMode);
        const extracted = (result.data || {}) as Partial<BudgetData>;
        const nextBudgetData = {
          ...createEmptyBudgetData(mode),
          ...extracted,
          totalPrice: normalizeExtractedCurrency(extracted.totalPrice),
          dePrice: normalizeExtractedCurrency(extracted.dePrice),
          porPrice: normalizeExtractedCurrency(extracted.porPrice),
          discountAmount: normalizeExtractedCurrency(extracted.discountAmount),
          basePackagePrice: normalizeExtractedCurrency(extracted.basePackagePrice),
          chargesPrice: normalizeExtractedCurrency(extracted.chargesPrice),
          boardingTaxPrice: normalizeExtractedCurrency(extracted.boardingTaxPrice),
          originalTotalPrice: normalizeExtractedCurrency(extracted.originalTotalPrice),
          couponDiscountValue: normalizeExtractedCurrency(extracted.couponDiscountValue),
          promotionalBasePrice: normalizeExtractedCurrency(extracted.promotionalBasePrice),
          finalPrice: normalizeExtractedCurrency(extracted.finalPrice),
          pricePerPerson: normalizeExtractedCurrency(extracted.pricePerPerson),
          usedDiscountCoupon: Boolean(
            extracted.usedDiscountCoupon ?? extracted.usedCouponDiscount
          ),
          usedCouponDiscount: Boolean(
            extracted.usedCouponDiscount ?? extracted.usedDiscountCoupon
          ),
          mode,
        };

        setBudgetData(nextBudgetData);
        setIncludedItems(createIncludedItemsForBudget(nextBudgetData));
      } else if (isCheckin) {
        const extracted = (result.data || {}) as Partial<CheckinData>;

        setCheckinData({
          ...getEmptyCheckinData(),
          ...extracted,
        });
      } else if (isHotelDo) {
        const extracted = (result.data || {}) as Partial<HotelDoData>;
        const nextHotelDoData = {
          ...createEmptyHotelDoData(),
          ...extracted,
          valor_total: normalizeExtractedCurrency(extracted.valor_total),
          totalPrice: normalizeExtractedCurrency(extracted.totalPrice),
        };

        setHotelDoData(nextHotelDoData);
        setIncludedItems(createIncludedItemsForHotelDo(nextHotelDoData));
      }

      if (result.warning) {
        setWarning(result.warning);
      } else if (!extractedText.trim() && !hasAnyData(dataObj)) {
        setWarning(
          "Nao foi possivel identificar os dados automaticamente. Preencha os campos manualmente."
        );
      } else {
        setWarning("Revise os dados extraidos antes de gerar a mensagem.");
      }

      setStep("review");
    } catch (err) {
      setError(
        err instanceof Error ? err.message : "Erro inesperado ao extrair os dados."
      );

      if (isBudget) {
        const emptyBudget = createEmptyBudgetData(getDefaultBudgetMode(selectedMode));
        setBudgetData(emptyBudget);
        setIncludedItems(createIncludedItemsForBudget(emptyBudget));
      } else if (isCheckin) {
        setCheckinData(getEmptyCheckinData());
      } else {
        const emptyHotelDo = createEmptyHotelDoData();
        setHotelDoData(emptyHotelDo);
        setIncludedItems(createIncludedItemsForHotelDo(emptyHotelDo));
      }

      setRawText("");
      setRawTextItems([]);
      setDiagnosticsDebug(null);
      setStep("review");
    } finally {
      setIsExtracting(false);
    }
  };

  const handleGenerate = () => {
    try {
      setIsGenerating(true);
      setError(null);
      setOutput("");

      if (isBudget) {
        const validationError = validateBudgetData(budgetData);

        if (validationError) {
          setError(validationError);
          return;
        }

        setOutput(generateBudgetMessage(budgetData));
      } else if (isCheckin) {
        const validationError = validateCheckinData(checkinData);

        if (validationError) {
          setError(validationError);
          return;
        }

        setOutput(generateCheckinMessage(checkinData));
      } else {
        const validationError = validateHotelDoData(hotelDoData);

        if (validationError) {
          setError(validationError);
          return;
        }

        setOutput(generateHotelDoMessage(hotelDoData));
      }

      setStep("result");
    } catch {
      setError("Nao foi possivel gerar a mensagem. Revise os campos e tente novamente.");
    } finally {
      setIsGenerating(false);
    }
  };

  const handleGenerateVisualProposal = () => {
    try {
      setError(null);

      const validationError = isBudget
        ? validateBudgetForVisualProposal(budgetData)
        : isHotelDo
          ? validateHotelDoForVisualProposal(hotelDoData)
          : "Proposta visual indisponivel para este modulo.";

      if (validationError) {
        setError(validationError);
        return;
      }

      setIsVisualProposalEnabled(true);
      setStep("result");
    } catch {
      setError("Nao foi possivel gerar a proposta visual. Revise os campos e tente novamente.");
    }
  };

  const isLoading = isExtracting || isGenerating;
  const canExtract = files.length > 0 || message.trim().length > 0;

  if (isEmissoesVip) {
    return <EmissoesVipAgentForm agent={agent} />;
  }

  if (isPromocoesPontos) {
    return <PromocoesPontosAgentForm agent={agent} />;
  }

  if (isIddas) {
    return <IddasAgentForm agent={agent} />;
  }

  return (
    <div className="animate-fade-in space-y-8">
      <div className="space-y-2">
        <h2 className="text-2xl font-bold text-[#38BDF8]">{agent.title}</h2>
        <p className="text-sm leading-relaxed text-[#C7D2E1]">
          {agent.description}
        </p>
      </div>

      <div
        className={
          supportsVisualProposal
            ? "grid grid-cols-1 items-start gap-6 xl:grid-cols-[minmax(0,1fr)_540px]"
            : "space-y-8"
        }
      >
        <div className="min-w-0 space-y-6">
      <div className="space-y-6 rounded-3xl border border-[#314158] bg-[#172338]/95 p-6 shadow-[0_18px_45px_rgba(0,0,0,0.28)] backdrop-blur-sm md:p-8">
        {agent.hasModeSelector && agent.modes && agent.modes.length > 0 && (
          <ModeSelector
            modes={agent.modes}
            onSelectMode={(mode) => {
              setSelectedMode(mode);
              if (isBudget) {
                const nextBudgetData = {
                  ...budgetData,
                  mode: getDefaultBudgetMode(mode),
                };

                setBudgetData(nextBudgetData);
                setIncludedItems((currentItems) =>
                  syncIncludedItemsWithBudgetData(currentItems, nextBudgetData)
                );
                setIsVisualProposalEnabled(false);
                setManualIncludedKeys([]);
              }
            }}
            selectedMode={selectedMode}
          />
        )}

        <FileUpload
          allowedFileTypes={agent.allowedFileTypes}
          error={fileError}
          files={files}
          label={agent.uploadLabel}
          multiple={supportsVisualProposal}
          onFilesChange={handleFilesChange}
        />

        <HybridTextInput
          onChange={setMessage}
          onFilesAdded={handleFilesAddedFromText}
          rows={isHotelDo ? 5 : 4}
          value={message}
        />

        {step === "upload" && (
          <div className="flex flex-col gap-3 sm:flex-row">
            <button
              className={`inline-flex flex-1 items-center justify-center gap-2 rounded-2xl px-6 py-3.5 text-sm font-bold transition-all duration-300 ease-out ${
                  isLoading || !canExtract
                  ? "cursor-not-allowed bg-[#0EA5E9]/60 text-white/70"
                  : "bg-[#0EA5E9] text-white hover:scale-[1.01] hover:bg-[#38BDF8] hover:shadow-xl hover:shadow-[#38BDF8]/20 active:scale-[0.99]"
              }`}
              disabled={isLoading || !canExtract}
              onClick={handleExtract}
              title={!canExtract ? "Envie um arquivo ou cole o texto da cotação." : undefined}
            >
              {isExtracting ? (
                <>
                  <svg className="h-5 w-5 animate-spin" fill="none" viewBox="0 0 24 24">
                    <circle
                      className="opacity-25"
                      cx="12"
                      cy="12"
                      r="10"
                      stroke="currentColor"
                      strokeWidth="4"
                    />
                    <path
                      className="opacity-75"
                      d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4zm2 5.291A7.962 7.962 0 014 12H0c0 3.042 1.135 5.824 3 7.938l3-2.647z"
                      fill="currentColor"
                    />
                  </svg>
                  Extraindo dados {files.length > 1 ? "dos arquivos" : "do arquivo"}...
                </>
              ) : (
                <>
                  <svg className="h-5 w-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                    <path
                      d="M9 5H7a2 2 0 00-2 2v12a2 2 0 002 2h10a2 2 0 002-2V7a2 2 0 00-2-2h-2M9 5a2 2 0 002 2h2a2 2 0 002-2M9 5a2 2 0 012-2h2a2 2 0 012 2m-3 7h3m-3 4h3m-6-4h.01M9 16h.01"
                      strokeLinecap="round"
                      strokeLinejoin="round"
                      strokeWidth={2}
                    />
                  </svg>
                  {agent.extractButtonLabel}
                </>
              )}
            </button>
            <button
              className="rounded-2xl border border-[#314158] bg-[#172338] px-6 py-3.5 text-sm font-semibold text-slate-100 transition-all duration-300 hover:border-[#38BDF8]/60 hover:bg-[#22324D] active:scale-[0.98] disabled:cursor-not-allowed disabled:opacity-50"
              disabled={isLoading}
              onClick={handleClear}
            >
              Limpar
            </button>
          </div>
        )}
      </div>

      {warning && step !== "upload" && (
        <div className="animate-fade-in rounded-2xl border border-amber-400/30 bg-amber-500/10 p-4">
          <div className="flex items-start gap-3">
            <div className="mt-0.5 rounded-lg bg-amber-500/10 p-1">
              <svg
                className="h-4 w-4 text-amber-300"
                fill="none"
                stroke="currentColor"
                viewBox="0 0 24 24"
              >
                <path
                  d="M12 9v2m0 4h.01m-6.938 4h13.856c1.54 0 2.502-1.667 1.732-2.5L13.732 4c-.77-.833-1.732-.833-2.5 0L4.268 16.5c-.77.833.192 2.5 1.732 2.5z"
                  strokeLinecap="round"
                  strokeLinejoin="round"
                  strokeWidth={2}
                />
              </svg>
            </div>
            <p className="text-sm font-medium leading-relaxed text-amber-300">
              {warning}
            </p>
          </div>
        </div>
      )}

      {step !== "upload" && (
        <details className="group">
          <summary className="cursor-pointer text-xs text-[#93A4B8] transition-colors hover:text-[#38BDF8]">
            Texto extraido {rawTextItems.length > 1 ? "dos arquivos" : "do arquivo"}
          </summary>
          {rawTextItems.length > 0 && (
            <p className="mt-2 rounded-xl border border-[#314158] bg-[#0D1728] p-3 text-xs font-medium text-[#C7D2E1]">
              Arquivos processados: {rawTextItems.length}
            </p>
          )}
          {rawText && rawText.trim() ? (
            <textarea
              className="mt-2 w-full resize-none rounded-xl border border-[#314158] bg-[#0D1728] p-3 text-xs text-[#DCE7F5] focus:outline-none"
              readOnly
              rows={6}
              value={rawText}
            />
          ) : (
            <p className="mt-2 rounded-xl border border-[#314158] bg-[#0D1728] p-3 text-xs text-[#C7D2E1]">
              Nenhum texto foi identificado automaticamente.
            </p>
          )}
          {rawTextItems.length > 0 && (
            <div className="mt-2 space-y-2">
              {rawTextItems.map((item, index) => (
                <details
                  key={`${item.filename}-${index}`}
                  className="rounded-xl border border-[#314158] bg-[#111C2E] p-3"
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

      {supportsVisualProposal && step !== "upload" && (
        <ExtractionDiagnosticsPanel debug={diagnosticsDebug} />
      )}

      {step !== "upload" && (
        <div className="space-y-6">
          {isBudget ? (
            <BudgetFieldsForm
              data={budgetData}
              onChange={(nextData) => {
                handleBudgetDataChange(nextData);
              }}
            />
          ) : isCheckin ? (
            <CheckinFieldsForm data={checkinData} onChange={setCheckinData} />
          ) : (
            <HotelDoFieldsForm
              data={hotelDoData}
              onChange={handleHotelDoDataChange}
            />
          )}

          {supportsVisualProposal && (
            <IncludedItemsSelector
              items={includedItems}
              onChange={handleIncludedItemsChange}
            />
          )}

          <div className="flex flex-col gap-3 sm:flex-row">
            <button
              className={`inline-flex flex-1 items-center justify-center gap-2 rounded-2xl px-6 py-3.5 text-sm font-bold transition-all duration-300 ease-out ${
                isGenerating
                  ? "cursor-not-allowed bg-[#0EA5E9]/60 text-white/70"
                  : "bg-[#0EA5E9] text-white hover:scale-[1.01] hover:bg-[#38BDF8] hover:shadow-xl hover:shadow-[#38BDF8]/20 active:scale-[0.99]"
              }`}
              disabled={isLoading}
              onClick={handleGenerate}
            >
              {isGenerating ? (
                <>
                  <svg className="h-5 w-5 animate-spin" fill="none" viewBox="0 0 24 24">
                    <circle
                      className="opacity-25"
                      cx="12"
                      cy="12"
                      r="10"
                      stroke="currentColor"
                      strokeWidth="4"
                    />
                    <path
                      className="opacity-75"
                      d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4zm2 5.291A7.962 7.962 0 014 12H0c0 3.042 1.135 5.824 3 7.938l3-2.647z"
                      fill="currentColor"
                    />
                  </svg>
                  Gerando mensagem...
                </>
              ) : (
                <>
                  <svg className="h-5 w-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                    <path
                      d="M13 10V3L4 14h7v7l9-11h-7z"
                      strokeLinecap="round"
                      strokeLinejoin="round"
                      strokeWidth={2}
                    />
                  </svg>
                  {isBudget ? "Gerar mensagem WhatsApp" : agent.generateButtonLabel}
                </>
              )}
            </button>
            {supportsVisualProposal && (
              <button
                className="inline-flex flex-1 items-center justify-center gap-2 rounded-2xl border border-[#2EA7F0] bg-[#123A68] px-6 py-3.5 text-sm font-bold text-white transition-all duration-300 ease-out hover:scale-[1.01] hover:bg-[#0EA5E9] hover:shadow-xl hover:shadow-[#38BDF8]/20 active:scale-[0.99] disabled:cursor-not-allowed disabled:opacity-60"
                disabled={isLoading}
                onClick={handleGenerateVisualProposal}
              >
                <svg
                  className="h-5 w-5"
                  fill="none"
                  stroke="currentColor"
                  viewBox="0 0 24 24"
                >
                  <path
                    d="M4 16l4.586-4.586a2 2 0 012.828 0L16 16m-2-2 1.586-1.586a2 2 0 012.828 0L20 14m-6-6h.01M6 20h12a2 2 0 002-2V6a2 2 0 00-2-2H6a2 2 0 00-2 2v12a2 2 0 002 2z"
                    strokeLinecap="round"
                    strokeLinejoin="round"
                    strokeWidth={2}
                  />
                </svg>
                Gerar proposta visual
              </button>
            )}
            <button
              className="rounded-2xl border border-[#314158] bg-[#172338] px-6 py-3.5 text-sm font-semibold text-slate-100 transition-all duration-300 hover:border-[#38BDF8]/60 hover:bg-[#22324D] active:scale-[0.98] disabled:cursor-not-allowed disabled:opacity-50"
              disabled={isLoading}
              onClick={handleClear}
            >
              Limpar
            </button>
          </div>
        </div>
      )}

      {error && <ErrorMessage error={error} />}

      {output && <ResultBox output={output} />}
        </div>

        {supportsVisualProposal && (
          <aside className="min-w-0 space-y-4 xl:sticky xl:top-6">
            {visualProposalData ? (
              <VisualProposal data={visualProposalData} />
            ) : (
              <div className="rounded-3xl border border-dashed border-[#35506D] bg-[#111C2E]/85 p-6 text-sm font-medium leading-relaxed text-[#93A4B8] shadow-[0_12px_35px_rgba(0,0,0,0.22)]">
                Preencha os dados e clique em Gerar proposta visual para visualizar a proposta aqui.
              </div>
            )}
          </aside>
        )}
      </div>
    </div>
  );
}
