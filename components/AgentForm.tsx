"use client";

import { useMemo, useState } from "react";
import { AgentConfig, ExtractResponse } from "@/types/agent";
import {
  BudgetData,
  BudgetMode,
  createEmptyBudgetData,
} from "@/types/budget";
import type { IncludedItem, IncludedItemKey } from "@/types/proposal";
import { CheckinData } from "@/types/checkin";
import { HotelDoData, createEmptyHotelDoData } from "@/types/hotelDo";
import { getEmptyCheckinData } from "@/lib/defaults";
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
import ResultBox from "./ResultBox";
import ErrorMessage from "./ErrorMessage";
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

export default function AgentForm({ agent }: AgentFormProps) {
  const isBudget = agent.id === "orcamento_viagem_whatsapp";
  const isCheckin = agent.id === "checkin_mrl";
  const isHotelDo = agent.id === "hotel_do";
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

      const hasFiles = files.length > 0;

      if (!hasFiles && !isHotelDo && !(isBudget && message.trim())) {
        throw new Error("Envie pelo menos um arquivo ou informe os dados manualmente.");
      }

      if (isHotelDo && !hasFiles && !message.trim()) {
        throw new Error("Envie um arquivo ou cole um texto antes de extrair.");
      }

      if (isBudget && agent.hasModeSelector && !selectedMode) {
        throw new Error("Selecione o tipo de atendimento.");
      }

      const formData = new FormData();
      formData.append("agent_id", agent.id);
      formData.append("message", message.trim());
      formData.append("text", message.trim());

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
      console.log("Resultado /api/extract:", result);

      if (!response.ok || !result.success) {
        throw new Error(result.error || "Nao foi possivel extrair os dados.");
      }

      const extractedText = result.rawText || result.raw_text || "";
      const extractedTextItems = result.rawTexts || result.raw_texts || [];
      console.log("rawText recebido:", result.rawText);
      console.log("raw_text recebido:", result.raw_text);
      console.log("extractedText final:", extractedText);

      const dataObj = (result.data || {}) as Record<string, unknown>;
      setRawText(extractedText);
      setRawTextItems(extractedTextItems);

      if (isBudget) {
        const mode = getDefaultBudgetMode(selectedMode);
        const extracted = (result.data || {}) as Partial<BudgetData>;
        const nextBudgetData = {
          ...createEmptyBudgetData(mode),
          ...extracted,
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

  return (
    <div className="animate-fade-in space-y-8">
      <div className="space-y-2">
        <h2 className="text-2xl font-bold text-[#0B3D91]">{agent.title}</h2>
        <p className="text-sm leading-relaxed text-slate-500">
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
      <div className="space-y-6 rounded-3xl border border-slate-200/80 bg-white/80 p-6 shadow-xl shadow-slate-200/50 backdrop-blur-sm md:p-8">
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

        <div className="space-y-2">
          <label className="block text-sm font-semibold text-[#344054]">
            Texto complementar{" "}
            <span className="font-normal text-slate-400">(opcional)</span>
          </label>
          <textarea
            className="w-full resize-none rounded-2xl border border-slate-200 bg-[#F7F8FA] px-4 py-3 text-sm text-[#344054] placeholder:text-slate-400 transition-all duration-300 focus:border-[#0B3D91]/50 focus:outline-none focus:ring-2 focus:ring-[#0B3D91]/30"
            onChange={(event) => setMessage(event.target.value)}
            placeholder={agent.textPlaceholder}
            rows={isHotelDo ? 5 : 3}
            value={message}
          />
        </div>

        {step === "upload" && (
          <div className="flex flex-col gap-3 sm:flex-row">
            <button
              className={`inline-flex flex-1 items-center justify-center gap-2 rounded-2xl px-6 py-3.5 text-sm font-bold transition-all duration-300 ease-out ${
                isExtracting
                  ? "cursor-not-allowed bg-[#0B3D91]/70 text-white/80"
                  : "bg-gradient-to-r from-[#0B3D91] to-[#1a5bc4] text-white hover:scale-[1.01] hover:shadow-xl hover:shadow-[#0B3D91]/30 active:scale-[0.99]"
              }`}
              disabled={isLoading}
              onClick={handleExtract}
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
              className="rounded-2xl border border-slate-200 bg-white px-6 py-3.5 text-sm font-semibold text-[#344054] transition-all duration-300 hover:border-slate-300 hover:bg-slate-50 active:scale-[0.98] disabled:cursor-not-allowed disabled:opacity-50"
              disabled={isLoading}
              onClick={handleClear}
            >
              Limpar
            </button>
          </div>
        )}
      </div>

      {warning && step !== "upload" && (
        <div className="animate-fade-in rounded-2xl border border-amber-200 bg-amber-50 p-4">
          <div className="flex items-start gap-3">
            <div className="mt-0.5 rounded-lg bg-amber-100 p-1">
              <svg
                className="h-4 w-4 text-amber-600"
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
            <p className="text-sm font-medium leading-relaxed text-amber-700">
              {warning}
            </p>
          </div>
        </div>
      )}

      {step !== "upload" && (
        <details className="group">
          <summary className="cursor-pointer text-xs text-slate-400 transition-colors hover:text-slate-600">
            Texto extraido {rawTextItems.length > 1 ? "dos arquivos" : "do arquivo"}
          </summary>
          {rawTextItems.length > 0 && (
            <p className="mt-2 rounded-xl border border-slate-100 bg-slate-50 p-3 text-xs font-medium text-slate-500">
              Arquivos processados: {rawTextItems.length}
            </p>
          )}
          {rawText && rawText.trim() ? (
            <textarea
              className="mt-2 w-full resize-none rounded-xl border border-slate-100 bg-slate-50 p-3 text-xs text-slate-500 focus:outline-none"
              readOnly
              rows={6}
              value={rawText}
            />
          ) : (
            <p className="mt-2 rounded-xl border border-slate-100 bg-slate-50 p-3 text-xs text-slate-500">
              Nenhum texto foi identificado automaticamente.
            </p>
          )}
          {rawTextItems.length > 0 && (
            <div className="mt-2 space-y-2">
              {rawTextItems.map((item, index) => (
                <details
                  key={`${item.filename}-${index}`}
                  className="rounded-xl border border-slate-100 bg-white p-3"
                >
                  <summary className="cursor-pointer text-xs font-semibold text-slate-500">
                    Arquivo {index + 1}: {item.filename} [{item.source_type}]
                  </summary>
                  <textarea
                    className="mt-2 w-full resize-none rounded-lg border border-slate-100 bg-slate-50 p-3 text-xs text-slate-500 focus:outline-none"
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
                  ? "cursor-not-allowed bg-[#0B3D91]/70 text-white/80"
                  : "bg-gradient-to-r from-[#0B3D91] to-[#1a5bc4] text-white hover:scale-[1.01] hover:shadow-xl hover:shadow-[#0B3D91]/30 active:scale-[0.99]"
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
                className="inline-flex flex-1 items-center justify-center gap-2 rounded-2xl bg-gradient-to-r from-[#F97316] to-[#ea580c] px-6 py-3.5 text-sm font-bold text-white transition-all duration-300 ease-out hover:scale-[1.01] hover:shadow-xl hover:shadow-[#F97316]/25 active:scale-[0.99] disabled:cursor-not-allowed disabled:opacity-60"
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
              className="rounded-2xl border border-slate-200 bg-white px-6 py-3.5 text-sm font-semibold text-[#344054] transition-all duration-300 hover:border-slate-300 hover:bg-slate-50 active:scale-[0.98] disabled:cursor-not-allowed disabled:opacity-50"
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
              <div className="rounded-3xl border border-dashed border-slate-300 bg-white/70 p-6 text-sm font-medium leading-relaxed text-slate-500 shadow-sm">
                Preencha os dados e clique em Gerar proposta visual para visualizar a proposta aqui.
              </div>
            )}
          </aside>
        )}
      </div>
    </div>
  );
}
