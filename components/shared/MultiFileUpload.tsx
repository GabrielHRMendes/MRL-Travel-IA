"use client";

import { useCallback, useRef, useState } from "react";
import { formatFileSize } from "@/lib/fileUtils";

const ACCEPT_EXTENSIONS = [".jpg", ".jpeg", ".png", ".webp", ".pdf"];
const PASTE_IMAGE_TYPES = ["image/png", "image/jpeg", "image/webp"];

export interface MultiFileUploadProps {
  files: File[];
  onFilesChange: (files: File[]) => void;
  allowedFileTypes: string[];
  label?: string;
  error?: string;
  multiple?: boolean;
  pasteEnabled?: boolean;
  helpText?: string;
}

function clipboardFileName(type: string): string {
  const now = new Date();
  const pad = (value: number) => String(value).padStart(2, "0");
  const extension = type.split("/")[1] || "png";
  const stamp = [
    now.getFullYear(),
    pad(now.getMonth() + 1),
    pad(now.getDate()),
    "-",
    pad(now.getHours()),
    pad(now.getMinutes()),
    pad(now.getSeconds()),
  ].join("");

  return `clipboard-${stamp}.${extension === "jpeg" ? "jpg" : extension}`;
}

function getFileIcon(type: string) {
  if (type === "application/pdf") {
    return (
      <svg className="h-5 w-5 text-red-500" fill="currentColor" viewBox="0 0 24 24">
        <path d="M14,2H6A2,2 0 0,0 4,4V20A2,2 0 0,0 6,22H18A2,2 0 0,0 20,20V8L14,2M18,20H6V4H13V9H18V20M10.92,12.31C10.68,11.54 10.15,9.08 11.55,9.04C12.95,9 12.03,12.16 12.03,12.16C12.42,13.65 14.05,14.72 14.05,14.72C14.55,14.57 17.4,14.24 17,15.72C16.57,17.2 13.5,15.81 13.5,15.81C11.55,15.95 10.09,16.47 10.09,16.47C8.96,18.58 7.64,19.5 7.1,18.61C6.43,17.5 9.23,16.07 9.23,16.07C10.68,13.72 10.92,12.31 10.92,12.31Z" />
      </svg>
    );
  }

  return (
    <svg
      className="h-5 w-5 text-blue-500"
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
  );
}

export default function MultiFileUpload({
  files,
  onFilesChange,
  allowedFileTypes,
  label = "Envie o print ou PDF",
  error,
  multiple = false,
  pasteEnabled = true,
  helpText = "Arraste imagens aqui, clique para selecionar ou cole com Ctrl+V",
}: MultiFileUploadProps) {
  const inputRef = useRef<HTMLInputElement>(null);
  const [isDragOver, setIsDragOver] = useState(false);
  const [isFocused, setIsFocused] = useState(false);
  const [pasteMessage, setPasteMessage] = useState("");

  const acceptString = [...ACCEPT_EXTENSIONS, ...allowedFileTypes].join(",");

  const mergeFiles = useCallback(
    (incomingFiles: File[]) => {
      const nextFiles = multiple ? [...files, ...incomingFiles] : incomingFiles.slice(0, 1);
      onFilesChange(nextFiles);

      if (inputRef.current) {
        inputRef.current.value = "";
      }
    },
    [files, multiple, onFilesChange]
  );

  const handleDrop = useCallback(
    (event: React.DragEvent<HTMLDivElement>) => {
      event.preventDefault();
      setIsDragOver(false);
      mergeFiles(Array.from(event.dataTransfer.files));
    },
    [mergeFiles]
  );

  const handlePaste = useCallback(
    (event: React.ClipboardEvent<HTMLDivElement>) => {
      if (!pasteEnabled) return;

      const pastedFiles: File[] = [];

      for (const item of Array.from(event.clipboardData.items)) {
        const isAllowedImage =
          item.kind === "file" &&
          item.type.startsWith("image/") &&
          PASTE_IMAGE_TYPES.includes(item.type) &&
          allowedFileTypes.includes(item.type);

        if (!isAllowedImage) continue;

        const file = item.getAsFile();

        if (file) {
          pastedFiles.push(
            new File([file], clipboardFileName(file.type), { type: file.type })
          );
        }
      }

      if (pastedFiles.length > 0) {
        event.preventDefault();
        mergeFiles(pastedFiles);
        setPasteMessage("Imagem colada adicionada com sucesso.");
        window.setTimeout(() => setPasteMessage(""), 2500);
      }
    },
    [allowedFileTypes, mergeFiles, pasteEnabled]
  );

  const handleFileSelect = useCallback(
    (event: React.ChangeEvent<HTMLInputElement>) => {
      mergeFiles(Array.from(event.target.files || []));
    },
    [mergeFiles]
  );

  const handleRemoveFile = useCallback(
    (index: number) => {
      onFilesChange(files.filter((_, fileIndex) => fileIndex !== index));
    },
    [files, onFilesChange]
  );

  const handleClearFiles = useCallback(() => {
    onFilesChange([]);
    if (inputRef.current) {
      inputRef.current.value = "";
    }
  }, [onFilesChange]);

  const zoneClass = `relative cursor-pointer rounded-2xl border-2 border-dashed p-8 transition-all duration-300 ease-out focus:outline-none ${
    isDragOver || isFocused
      ? "scale-[1.01] border-[#38BDF8] bg-[#172338] shadow-[0_0_0_4px_rgba(56,189,248,0.10)]"
      : "border-[#35506D] bg-[#111C2E] hover:border-[#38BDF8] hover:bg-[#172338]"
  } ${error ? "border-red-400 bg-red-500/10" : ""}`;

  return (
    <div className="space-y-2" onPaste={handlePaste}>
      <label className="block text-sm font-semibold text-[#C7D2E1]">
        Upload do arquivo
      </label>

      {files.length === 0 ? (
        <div
          className={zoneClass}
          onClick={() => inputRef.current?.click()}
          onDragLeave={() => setIsDragOver(false)}
          onDragOver={(event) => {
            event.preventDefault();
            setIsDragOver(true);
          }}
          onDrop={handleDrop}
          onFocus={() => setIsFocused(true)}
          onBlur={() => setIsFocused(false)}
          tabIndex={0}
        >
          <div className="flex flex-col items-center gap-3">
            <div
              className={`rounded-2xl p-3 shadow-sm transition-colors duration-300 ${
                isDragOver || isFocused ? "bg-[#38BDF8]/14" : "bg-[#172338]"
              }`}
            >
              <svg
                className={`h-8 w-8 transition-colors duration-300 ${
                  isDragOver || isFocused ? "text-[#38BDF8]" : "text-[#93A4B8]"
                }`}
                fill="none"
                stroke="currentColor"
                viewBox="0 0 24 24"
              >
                <path
                  d="M7 16a4 4 0 01-.88-7.903A5 5 0 1115.9 6L16 6a5 5 0 011 9.9M15 13l-3-3m0 0l-3 3m3-3v12"
                  strokeLinecap="round"
                  strokeLinejoin="round"
                  strokeWidth={1.5}
                />
              </svg>
            </div>
            <div className="text-center">
              <p className="text-sm font-medium text-slate-100">{label}</p>
              <p className="mt-1 text-xs text-[#93A4B8]">
                {helpText} • JPG, PNG, WEBP ou PDF • Máx. 10MB
              </p>
            </div>
          </div>
          <input
            ref={inputRef}
            accept={acceptString}
            className="hidden"
            multiple={multiple}
            onChange={handleFileSelect}
            type="file"
          />
        </div>
      ) : (
        <div
          className="space-y-3 rounded-2xl focus:outline-none focus:ring-2 focus:ring-[#38BDF8]/25"
          onFocus={() => setIsFocused(true)}
          onBlur={() => setIsFocused(false)}
          tabIndex={0}
        >
          <button
            className="w-full rounded-2xl border border-dashed border-[#35506D] bg-[#111C2E] px-4 py-3 text-left text-sm font-medium text-[#38BDF8] transition-colors hover:border-[#38BDF8] hover:bg-[#172338]"
            onClick={() => inputRef.current?.click()}
            type="button"
          >
            Adicionar {multiple ? "mais arquivos" : "outro arquivo"} ou cole com Ctrl+V
          </button>
          <input
            ref={inputRef}
            accept={acceptString}
            className="hidden"
            multiple={multiple}
            onChange={handleFileSelect}
            type="file"
          />

          <div className="rounded-2xl border border-[#314158] bg-[#172338] p-4">
            <div className="mb-3 flex items-center justify-between gap-3">
              <p className="text-sm font-semibold text-slate-100">
                Arquivos selecionados: {files.length}
              </p>
              <button
                className="rounded-lg px-2 py-1 text-xs font-semibold text-[#93A4B8] transition-colors hover:bg-[#22324D] hover:text-red-300"
                onClick={handleClearFiles}
                type="button"
              >
                Limpar todos
              </button>
            </div>

            <ol className="space-y-2">
              {files.map((file, index) => (
                <li
                  className="flex items-center gap-3 rounded-xl border border-[#26364A] bg-[#111C2E] p-3"
                  key={`${file.name}-${file.size}-${index}`}
                >
                  <span className="text-xs font-semibold text-[#93A4B8]">
                    {index + 1}.
                  </span>
                  {getFileIcon(file.type)}
                  <div className="min-w-0 flex-1">
                    <p className="truncate text-sm font-medium text-slate-100">
                      {file.name}
                    </p>
                    <p className="text-xs text-[#93A4B8]">
                      {file.type || "arquivo"} • {formatFileSize(file.size)}
                    </p>
                  </div>
                  <button
                    className="rounded-lg p-1.5 text-[#93A4B8] transition-colors duration-200 hover:bg-red-500/10 hover:text-red-300"
                    onClick={() => handleRemoveFile(index)}
                    title="Remover arquivo"
                    type="button"
                  >
                    <svg
                      className="h-4 w-4"
                      fill="none"
                      stroke="currentColor"
                      viewBox="0 0 24 24"
                    >
                      <path
                        d="M6 18L18 6M6 6l12 12"
                        strokeLinecap="round"
                        strokeLinejoin="round"
                        strokeWidth={2}
                      />
                    </svg>
                  </button>
                </li>
              ))}
            </ol>
          </div>
        </div>
      )}

      {pasteMessage && (
        <p className="mt-1 text-xs font-semibold text-[#16A34A]">
          {pasteMessage}
        </p>
      )}
      {error && <p className="mt-1 text-xs text-red-300">{error}</p>}
    </div>
  );
}
