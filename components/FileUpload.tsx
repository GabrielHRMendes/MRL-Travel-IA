"use client";

import { useCallback, useRef, useState } from "react";
import { formatFileSize } from "@/lib/fileUtils";

const ACCEPT_EXTENSIONS = [".jpg", ".jpeg", ".png", ".webp", ".pdf"];

interface FileUploadProps {
  files: File[];
  onFilesChange: (files: File[]) => void;
  allowedFileTypes: string[];
  label?: string;
  error?: string;
  multiple?: boolean;
}

export default function FileUpload({
  files,
  onFilesChange,
  allowedFileTypes,
  label = "Envie o print ou PDF",
  error,
  multiple = false,
}: FileUploadProps) {
  const inputRef = useRef<HTMLInputElement>(null);
  const [isDragOver, setIsDragOver] = useState(false);

  const acceptString = [...ACCEPT_EXTENSIONS, ...allowedFileTypes].join(",");

  const mergeFiles = useCallback(
    (incomingFiles: File[]) => {
      onFilesChange(multiple ? [...files, ...incomingFiles] : incomingFiles.slice(0, 1));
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

  const handleDragOver = useCallback((event: React.DragEvent<HTMLDivElement>) => {
    event.preventDefault();
    setIsDragOver(true);
  }, []);

  const handleDragLeave = useCallback(() => {
    setIsDragOver(false);
  }, []);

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

  const getFileIcon = (type: string) => {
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
          strokeLinecap="round"
          strokeLinejoin="round"
          strokeWidth={2}
          d="M4 16l4.586-4.586a2 2 0 012.828 0L16 16m-2-2l1.586-1.586a2 2 0 012.828 0L20 14m-6-6h.01M6 20h12a2 2 0 002-2V6a2 2 0 00-2-2H6a2 2 0 00-2 2v12a2 2 0 002 2z"
        />
      </svg>
    );
  };

  return (
    <div className="space-y-2">
      <label className="block text-sm font-semibold text-[#344054]">
        Upload do arquivo
      </label>

      {files.length === 0 ? (
        <div
          onDrop={handleDrop}
          onDragOver={handleDragOver}
          onDragLeave={handleDragLeave}
          onClick={() => inputRef.current?.click()}
          className={`relative cursor-pointer rounded-2xl border-2 border-dashed p-8 transition-all duration-300 ease-out ${
            isDragOver
              ? "scale-[1.02] border-[#0B3D91] bg-[#EAF2FF]"
              : "border-slate-300 bg-[#F7F8FA] hover:border-[#0B3D91]/50 hover:bg-[#EAF2FF]/30"
          } ${error ? "border-red-400 bg-red-50" : ""}`}
        >
          <div className="flex flex-col items-center gap-3">
            <div
              className={`rounded-2xl p-3 shadow-sm transition-colors duration-300 ${
                isDragOver ? "bg-[#0B3D91]/10" : "bg-white"
              }`}
            >
              <svg
                className={`h-8 w-8 transition-colors duration-300 ${
                  isDragOver ? "text-[#0B3D91]" : "text-slate-400"
                }`}
                fill="none"
                stroke="currentColor"
                viewBox="0 0 24 24"
              >
                <path
                  strokeLinecap="round"
                  strokeLinejoin="round"
                  strokeWidth={1.5}
                  d="M7 16a4 4 0 01-.88-7.903A5 5 0 1115.9 6L16 6a5 5 0 011 9.9M15 13l-3-3m0 0l-3 3m3-3v12"
                />
              </svg>
            </div>
            <div className="text-center">
              <p className="text-sm font-medium text-[#344054]">{label}</p>
              <p className="mt-1 text-xs text-slate-400">
                Arraste ou clique para selecionar • JPG, PNG, WEBP ou PDF • Máx. 10MB
              </p>
            </div>
          </div>
          <input
            ref={inputRef}
            type="file"
            accept={acceptString}
            multiple={multiple}
            onChange={handleFileSelect}
            className="hidden"
          />
        </div>
      ) : (
        <div className="space-y-3">
          <button
            type="button"
            onClick={() => inputRef.current?.click()}
            className="w-full rounded-2xl border border-dashed border-[#0B3D91]/30 bg-[#EAF2FF]/30 px-4 py-3 text-left text-sm font-medium text-[#0B3D91] transition-colors hover:bg-[#EAF2FF]/60"
          >
            Adicionar {multiple ? "mais arquivos" : "outro arquivo"}
          </button>
          <input
            ref={inputRef}
            type="file"
            accept={acceptString}
            multiple={multiple}
            onChange={handleFileSelect}
            className="hidden"
          />

          <div className="rounded-2xl border border-[#0B3D91]/20 bg-[#EAF2FF]/50 p-4">
            <div className="mb-3 flex items-center justify-between gap-3">
              <p className="text-sm font-semibold text-[#344054]">
                Arquivos selecionados: {files.length}
              </p>
              <button
                type="button"
                onClick={handleClearFiles}
                className="rounded-lg px-2 py-1 text-xs font-semibold text-slate-500 transition-colors hover:bg-white hover:text-red-500"
              >
                Limpar todos
              </button>
            </div>

            <ol className="space-y-2">
              {files.map((file, index) => (
                <li
                  key={`${file.name}-${file.size}-${index}`}
                  className="flex items-center gap-3 rounded-xl bg-white/70 p-3"
                >
                  <span className="text-xs font-semibold text-slate-400">
                    {index + 1}.
                  </span>
                  {getFileIcon(file.type)}
                  <div className="min-w-0 flex-1">
                    <p className="truncate text-sm font-medium text-[#344054]">
                      {file.name}
                    </p>
                    <p className="text-xs text-slate-400">
                      {formatFileSize(file.size)}
                    </p>
                  </div>
                  <button
                    type="button"
                    onClick={() => handleRemoveFile(index)}
                    className="rounded-lg p-1.5 text-slate-400 transition-colors duration-200 hover:bg-red-100 hover:text-red-500"
                    title="Remover arquivo"
                  >
                    <svg
                      className="h-4 w-4"
                      fill="none"
                      stroke="currentColor"
                      viewBox="0 0 24 24"
                    >
                      <path
                        strokeLinecap="round"
                        strokeLinejoin="round"
                        strokeWidth={2}
                        d="M6 18L18 6M6 6l12 12"
                      />
                    </svg>
                  </button>
                </li>
              ))}
            </ol>
          </div>
        </div>
      )}

      {error && <p className="mt-1 text-xs text-red-500">{error}</p>}
    </div>
  );
}
