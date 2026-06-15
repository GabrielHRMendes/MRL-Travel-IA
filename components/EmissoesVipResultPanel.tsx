"use client";

import { useState } from "react";
import type { ReactNode } from "react";
import { Check, Copy, Download, FileText, MessageSquareText } from "lucide-react";

interface EmissoesVipResultPanelProps {
  calculationText: string;
  offerText: string;
  hasGeneratedOffer: boolean;
}

function CopyActionButton({
  label,
  text,
  disabled,
}: {
  label: string;
  text: string;
  disabled?: boolean;
}) {
  const [copied, setCopied] = useState(false);

  const handleCopy = async () => {
    if (disabled || !text.trim()) return;

    try {
      await navigator.clipboard.writeText(text);
    } catch {
      const textarea = document.createElement("textarea");
      textarea.value = text;
      textarea.style.position = "fixed";
      textarea.style.left = "-9999px";
      document.body.appendChild(textarea);
      textarea.select();
      document.execCommand("copy");
      document.body.removeChild(textarea);
    }

    setCopied(true);
    setTimeout(() => setCopied(false), 2200);
  };

  return (
    <button
      className={`inline-flex items-center justify-center gap-2 rounded-xl px-4 py-2.5 text-sm font-semibold transition-all duration-300 ${
        copied
          ? "bg-[#16A34A] text-white shadow-lg shadow-[#16A34A]/25"
          : "bg-[#172338] text-slate-100 ring-1 ring-[#314158] hover:bg-[#22324D]"
      } disabled:cursor-not-allowed disabled:opacity-50`}
      disabled={disabled}
      onClick={handleCopy}
      type="button"
    >
      {copied ? <Check className="h-4 w-4" /> : <Copy className="h-4 w-4" />}
      {copied ? "Copiado" : label}
    </button>
  );
}

function TextPanel({
  title,
  icon,
  text,
  emptyText,
}: {
  title: string;
  icon: ReactNode;
  text: string;
  emptyText: string;
}) {
  return (
    <section className="space-y-3 rounded-3xl border border-[#314158] bg-[#172338] p-5 shadow-[0_12px_35px_rgba(0,0,0,0.22)]">
      <div className="flex items-center gap-2">
        <div className="rounded-xl bg-[#38BDF8]/10 p-2 text-[#38BDF8]">
          {icon}
        </div>
        <h3 className="text-base font-bold text-slate-100">{title}</h3>
      </div>
      <pre className="min-h-36 whitespace-pre-wrap rounded-2xl border border-[#314158] bg-[#0D1728] p-4 font-[inherit] text-sm leading-relaxed text-[#DCE7F5]">
        {text.trim() ? text : emptyText}
      </pre>
    </section>
  );
}

export default function EmissoesVipResultPanel({
  calculationText,
  offerText,
  hasGeneratedOffer,
}: EmissoesVipResultPanelProps) {
  const combinedText = [calculationText, offerText].filter(Boolean).join("\n\n");

  const handleDownload = () => {
    if (!combinedText.trim()) return;

    const blob = new Blob([combinedText], {
      type: "text/plain;charset=utf-8",
    });
    const url = URL.createObjectURL(blob);
    const link = document.createElement("a");
    link.href = url;
    link.download = "orcamento-de-viagens-em-milhas.txt";
    link.click();
    URL.revokeObjectURL(url);
  };

  return (
    <div className="space-y-4">
      <TextPanel
        emptyText="A conferência aparece assim que houver dados para calcular."
        icon={<FileText className="h-4 w-4" />}
        text={calculationText}
        title="Conferência"
      />

      <TextPanel
        emptyText="Gere a oferta para visualizar o texto promocional."
        icon={<MessageSquareText className="h-4 w-4" />}
        text={hasGeneratedOffer ? offerText : ""}
        title="Oferta promocional"
      />

      <div className="grid grid-cols-1 gap-2 sm:grid-cols-2">
        <CopyActionButton label="Copiar conferência" text={calculationText} />
        <CopyActionButton
          disabled={!hasGeneratedOffer}
          label="Copiar oferta"
          text={offerText}
        />
        <CopyActionButton
          disabled={!hasGeneratedOffer}
          label="Copiar tudo"
          text={combinedText}
        />
        <button
          className="inline-flex items-center justify-center gap-2 rounded-xl bg-[#0EA5E9] px-4 py-2.5 text-sm font-semibold text-white transition-all duration-300 hover:bg-[#38BDF8] disabled:cursor-not-allowed disabled:opacity-50"
          disabled={!hasGeneratedOffer}
          onClick={handleDownload}
          type="button"
        >
          <Download className="h-4 w-4" />
          Baixar TXT
        </button>
      </div>
    </div>
  );
}
