"use client";

import { useMemo, useState } from "react";
import { RotateCcw, Sparkles, Wand2 } from "lucide-react";
import { AgentConfig, ExtractResponse, ExtractionDebug } from "@/types/agent";
import {
  PromotionPointsExtractedData,
  createEmptyPromotionPointsData,
  mergePromotionPointsExtraction,
} from "@/types/promocoesPontos";
import { generatePromocoesPontosSimpleText } from "@/lib/templates/promocoesPontosSimpleTemplate";
import {
  generatePromocoesPontosStandardText,
  validatePromotionPointsData,
} from "@/lib/templates/promocoesPontosStandardTemplate";
import { validateFile } from "@/lib/validators";
import ErrorMessage from "./ErrorMessage";
import ExtractionDiagnosticsPanel from "./ExtractionDiagnosticsPanel";
import FileUpload from "./FileUpload";
import HybridTextInput from "./shared/HybridTextInput";
import PromocoesPontosForm from "./PromocoesPontosForm";
import ResultBox from "./ResultBox";

interface PromocoesPontosAgentFormProps {
  agent: AgentConfig;
}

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

export default function PromocoesPontosAgentForm({
  agent,
}: PromocoesPontosAgentFormProps) {
  const [data, setData] = useState(createEmptyPromotionPointsData());
  const [message, setMessage] = useState("");
  const [files, setFiles] = useState<File[]>([]);
  const [fileError, setFileError] = useState<string | undefined>();
  const [rawText, setRawText] = useState("");
  const [rawTextItems, setRawTextItems] = useState<RawTextItem[]>([]);
  const [diagnosticsDebug, setDiagnosticsDebug] =
    useState<ExtractionDebug | null>(null);
  const [warning, setWarning] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [output, setOutput] = useState("");
  const [isExtracting, setIsExtracting] = useState(false);

  const previewText = useMemo(() => {
    const validation = validatePromotionPointsData(data);
    if (validation) return "";

    return data.templateMode === "standard"
      ? generatePromocoesPontosStandardText(data)
      : generatePromocoesPontosSimpleText(data);
  }, [data]);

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
    setOutput("");
  };

  const handleFilesAddedFromText = (incomingFiles: File[]) => {
    handleFilesChange([...files, ...incomingFiles]);
  };

  const handleClear = () => {
    setData(createEmptyPromotionPointsData());
    setMessage("");
    setFiles([]);
    setFileError(undefined);
    setRawText("");
    setRawTextItems([]);
    setDiagnosticsDebug(null);
    setWarning(null);
    setError(null);
    setOutput("");
    setIsExtracting(false);
  };

  const handleExtract = async () => {
    try {
      setIsExtracting(true);
      setError(null);
      setWarning(null);
      setDiagnosticsDebug(null);
      setOutput("");

      const manualText = message.trim();

      if (files.length === 0 && !manualText) {
        throw new Error("Envie um arquivo ou cole o texto da cotação.");
      }

      const formData = new FormData();
      formData.append("agent_id", agent.id);
      formData.append("message", manualText);
      formData.append("text", manualText);
      formData.append("raw_text_input", manualText);
      formData.append("link", data.link.trim());
      formData.append("debug", "true");

      for (const selectedFile of files) {
        formData.append("files", selectedFile);
      }

      if (files.length === 1) {
        formData.append("file", files[0]);
      }

      const response = await fetchWithTimeout("/api/extract", {
        method: "POST",
        body: formData,
      });
      const result = (await response.json()) as ExtractResponse;

      if (!response.ok || !result.success) {
        throw new Error(result.error || "Não foi possível extrair os dados.");
      }

      const extracted = (result.data || {}) as PromotionPointsExtractedData;
      const extractedText = result.rawText || result.raw_text || "";
      const extractedTextItems = result.rawTexts || result.raw_texts || [];

      setRawText(extractedText);
      setRawTextItems(extractedTextItems);
      setDiagnosticsDebug(result.debug || null);
      setData((current) => ({
        ...mergePromotionPointsExtraction(current, extracted),
        link: extracted.link || current.link,
      }));
      setWarning(
        result.warning || "Revise os dados extraídos antes de gerar o texto."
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
    const validationError = validatePromotionPointsData(data);

    if (validationError) {
      setError(validationError);
      setOutput("");
      return;
    }

    setError(null);
    setOutput(previewText);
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
            <FileUpload
              allowedFileTypes={agent.allowedFileTypes}
              error={fileError}
              files={files}
              label={agent.uploadLabel}
              multiple
              onFilesChange={handleFilesChange}
            />

            <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
              <div className="space-y-2 sm:col-span-2">
                <label className="block text-sm font-semibold text-[#C7D2E1]">
                  Link promocional{" "}
                  <span className="font-normal text-[#93A4B8]">(opcional)</span>
                </label>
                <input
                  className="w-full rounded-2xl border border-[#324156] bg-[#111C2E] px-4 py-3 text-sm text-slate-100 placeholder:text-[#7F91A8] transition-all duration-300 focus:border-[#38BDF8] focus:outline-none focus:ring-2 focus:ring-[#38BDF8]/25"
                  onChange={(event) =>
                    setData((current) => ({ ...current, link: event.target.value }))
                  }
                  placeholder="https://..."
                  type="url"
                  value={data.link}
                />
              </div>
              <div className="sm:col-span-2">
                <HybridTextInput
                  onChange={setMessage}
                  onFilesAdded={handleFilesAddedFromText}
                  rows={4}
                  value={message}
                />
              </div>
            </div>

            <div className="flex flex-col gap-3 sm:flex-row">
              <button
                className={`inline-flex flex-1 items-center justify-center gap-2 rounded-2xl px-6 py-3.5 text-sm font-bold transition-all duration-300 ease-out ${
                  isExtracting || !canExtract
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

          <PromocoesPontosForm
            data={data}
            onChange={(nextData) => {
              setData(nextData);
              setOutput("");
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
          <div className="rounded-3xl border border-[#314158] bg-[#172338] p-5 shadow-[0_18px_45px_rgba(0,0,0,0.28)]">
            <h3 className="mb-3 text-base font-bold text-slate-100">
              Preview do texto
            </h3>
            <pre className="min-h-80 whitespace-pre-wrap rounded-2xl border border-[#314158] bg-[#0D1728] p-4 font-[inherit] text-sm leading-relaxed text-[#DCE7F5]">
              {previewText || "Preencha os dados principais para visualizar o texto."}
            </pre>
          </div>

          {output && <ResultBox output={output} />}
        </aside>
      </div>
    </div>
  );
}
