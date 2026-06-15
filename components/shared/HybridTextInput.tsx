"use client";

import {
  useCallback,
  useEffect,
  useRef,
  useState,
  type ClipboardEvent,
} from "react";

const PASTE_IMAGE_TYPES = ["image/png", "image/jpeg", "image/webp"];

export type HybridTextInputProps = {
  value: string;
  onChange: (value: string) => void;
  onFilesAdded?: (files: File[]) => void;
  placeholder?: string;
  label?: string;
  imagePasteEnabled?: boolean;
  rows?: number;
  helperText?: string;
};

function clipboardFileName(type: string): string {
  const now = new Date();
  const pad = (value: number) => String(value).padStart(2, "0");
  const extension = type.split("/")[1] || "png";
  const normalizedExtension = extension === "jpeg" ? "jpg" : extension;
  const stamp = [
    now.getFullYear(),
    pad(now.getMonth() + 1),
    pad(now.getDate()),
    "-",
    pad(now.getHours()),
    pad(now.getMinutes()),
    pad(now.getSeconds()),
  ].join("");

  return `clipboard-${stamp}.${normalizedExtension}`;
}

export default function HybridTextInput({
  value,
  onChange,
  onFilesAdded,
  placeholder = "Cole aqui o texto da cotação, informações adicionais ou use Ctrl+V para colar uma imagem copiada...",
  label = "Cole a cotação em texto ou adicione informações complementares",
  imagePasteEnabled = true,
  rows = 4,
  helperText = "Você pode colar texto da cotação ou pressionar Ctrl+V para adicionar uma imagem copiada.",
}: HybridTextInputProps) {
  const [feedback, setFeedback] = useState("");
  const feedbackTimeoutRef = useRef<number | null>(null);

  const showFeedback = useCallback((message: string) => {
    setFeedback(message);

    if (feedbackTimeoutRef.current) {
      window.clearTimeout(feedbackTimeoutRef.current);
    }

    feedbackTimeoutRef.current = window.setTimeout(() => {
      setFeedback("");
      feedbackTimeoutRef.current = null;
    }, 2800);
  }, []);

  useEffect(() => {
    return () => {
      if (feedbackTimeoutRef.current) {
        window.clearTimeout(feedbackTimeoutRef.current);
      }
    };
  }, []);

  const handlePaste = useCallback(
    (event: ClipboardEvent<HTMLTextAreaElement>) => {
      if (!imagePasteEnabled || !onFilesAdded) {
        return;
      }

      const imageFiles: File[] = [];

      for (const item of Array.from(event.clipboardData.items)) {
        const isAllowedImage =
          item.kind === "file" &&
          item.type.startsWith("image/") &&
          PASTE_IMAGE_TYPES.includes(item.type);

        if (!isAllowedImage) {
          continue;
        }

        const file = item.getAsFile();

        if (file) {
          imageFiles.push(
            new File([file], clipboardFileName(file.type), { type: file.type })
          );
        }
      }

      if (imageFiles.length > 0) {
        event.preventDefault();
        onFilesAdded(imageFiles);
        showFeedback(
          imageFiles.length === 1
            ? "Imagem colada e adicionada para extração."
            : "Imagens coladas e adicionadas para extração."
        );
      }
    },
    [imagePasteEnabled, onFilesAdded, showFeedback]
  );

  return (
    <div className="space-y-2">
      <label className="block text-sm font-semibold text-[#C7D2E1]">
        {label}
      </label>
      <textarea
        className="w-full resize-none rounded-2xl border border-[#2EA7F0]/45 bg-[#111C2E] px-4 py-3 text-sm text-slate-100 placeholder:text-[#7F91A8] transition-all duration-300 focus:border-[#38BDF8] focus:outline-none focus:ring-2 focus:ring-[#38BDF8]/25"
        onChange={(event) => onChange(event.target.value)}
        onPaste={handlePaste}
        placeholder={placeholder}
        rows={rows}
        value={value}
      />
      <p className="text-xs leading-relaxed text-[#93A4B8]">{helperText}</p>
      {feedback && (
        <p className="text-xs font-semibold text-[#16A34A]">{feedback}</p>
      )}
    </div>
  );
}
