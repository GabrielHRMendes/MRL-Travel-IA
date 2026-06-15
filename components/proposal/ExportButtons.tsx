"use client";

import type { RefObject } from "react";
import { useState } from "react";
import {
  AlertCircle,
  CheckCircle2,
  Copy,
  Download,
  FileText,
  Image as ImageIcon,
  ImageDown,
} from "lucide-react";
import {
  copyElementAsImage,
  copyTextToClipboard,
  exportElementAsPdf,
  exportElementAsPng,
} from "@/lib/proposal/exportProposal";

type Props = {
  targetRef: RefObject<HTMLElement | null>;
  filenameBase?: string;
  textToCopy?: string;
};

function slugify(value: string) {
  return value
    .normalize("NFD")
    .replace(/[\u0300-\u036f]/g, "")
    .toLowerCase()
    .replace(/[^a-z0-9]+/g, "-")
    .replace(/(^-|-$)+/g, "");
}

export default function ExportButtons({
  targetRef,
  filenameBase = "proposta-mrl-travel",
  textToCopy = "",
}: Props) {
  const [busyAction, setBusyAction] = useState<
    "copy-image" | "copy-text" | "png" | "pdf" | null
  >(null);
  const [feedback, setFeedback] = useState<{
    type: "success" | "error";
    message: string;
  } | null>(null);
  const safeFilenameBase = slugify(filenameBase) || "proposta-mrl-travel";

  const runAction = async (
    action: typeof busyAction,
    callback: () => Promise<void>,
    successMessage: string
  ) => {
    if (!action) return;

    try {
      setBusyAction(action);
      setFeedback(null);
      await callback();
      setFeedback({ type: "success", message: successMessage });
      setTimeout(() => setFeedback(null), 2500);
    } catch (error) {
      setFeedback({
        type: "error",
        message:
          error instanceof Error
            ? error.message
            : "Não foi possível concluir a ação.",
      });
    } finally {
      setBusyAction(null);
    }
  };

  const handleCopyImage = async () => {
    if (!targetRef.current) {
      return;
    }

    await runAction(
      "copy-image",
      () => copyElementAsImage(targetRef.current as HTMLElement),
      "Imagem copiada!"
    );
  };

  const handleCopyText = async () => {
    await runAction(
      "copy-text",
      () => copyTextToClipboard(textToCopy),
      "Texto copiado!"
    );
  };

  const handleExportPng = async () => {
    if (!targetRef.current) {
      return;
    }

    await runAction(
      "png",
      () => exportElementAsPng(targetRef.current as HTMLElement, `${safeFilenameBase}.png`),
      "PNG baixado."
    );
  };

  const handleExportPdf = async () => {
    if (!targetRef.current) {
      return;
    }

    await runAction(
      "pdf",
      () => exportElementAsPdf(targetRef.current as HTMLElement, `${safeFilenameBase}.pdf`),
      "PDF baixado."
    );
  };

  const isBusy = Boolean(busyAction);
  const buttonClass =
    "inline-flex min-h-10 items-center justify-center gap-2 rounded-xl px-3 py-2 text-xs font-extrabold transition-all duration-300 active:scale-[0.98] disabled:cursor-not-allowed disabled:opacity-60";

  return (
    <div className="space-y-2">
      <div className="grid grid-cols-2 gap-2">
        <button
          className={`${buttonClass} bg-[#0EA5E9] text-white hover:bg-[#38BDF8] hover:shadow-lg hover:shadow-[#38BDF8]/20`}
          disabled={isBusy}
          onClick={handleCopyImage}
          type="button"
        >
          <ImageIcon className="h-4 w-4" strokeWidth={2.2} />
          {busyAction === "copy-image" ? "Copiando..." : "Copiar como imagem"}
        </button>
        <button
          className={`${buttonClass} border border-[#314158] bg-[#172338] text-slate-100 hover:border-[#38BDF8]/60 hover:bg-[#22324D]`}
          disabled={isBusy || !textToCopy}
          onClick={handleCopyText}
          type="button"
        >
          <Copy className="h-4 w-4" strokeWidth={2.2} />
          {busyAction === "copy-text" ? "Copiando..." : "Copiar texto"}
        </button>
        <button
          className={`${buttonClass} bg-[#16A34A] text-white hover:bg-[#22C55E] hover:shadow-lg hover:shadow-[#22C55E]/20`}
          disabled={isBusy}
          onClick={handleExportPng}
          type="button"
        >
          <ImageDown className="h-4 w-4" strokeWidth={2.2} />
          {busyAction === "png" ? "Baixando..." : "Baixar PNG"}
        </button>
        <button
          className={`${buttonClass} border border-[#314158] bg-[#172338] text-slate-100 hover:border-[#38BDF8]/60 hover:bg-[#22324D]`}
          disabled={isBusy}
          onClick={handleExportPdf}
          type="button"
        >
          {busyAction === "pdf" ? (
            <Download className="h-4 w-4 animate-bounce" strokeWidth={2.2} />
          ) : (
            <FileText className="h-4 w-4" strokeWidth={2.2} />
          )}
          {busyAction === "pdf" ? "Gerando..." : "Baixar PDF"}
        </button>
      </div>

      {feedback && (
        <div
          className={`flex items-start gap-2 rounded-xl px-3 py-2 text-xs font-semibold ${
            feedback.type === "success"
              ? "border border-emerald-400/30 bg-emerald-500/10 text-emerald-300"
              : "border border-red-400/30 bg-red-500/10 text-red-300"
          }`}
        >
          {feedback.type === "success" ? (
            <CheckCircle2 className="mt-0.5 h-4 w-4 shrink-0" strokeWidth={2.2} />
          ) : (
            <AlertCircle className="mt-0.5 h-4 w-4 shrink-0" strokeWidth={2.2} />
          )}
          <span>{feedback.message}</span>
        </div>
      )}
    </div>
  );
}
