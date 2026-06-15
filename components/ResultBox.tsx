"use client";

import CopyButton from "./CopyButton";

interface ResultBoxProps {
  output: string;
}

export default function ResultBox({ output }: ResultBoxProps) {
  if (!output) return null;

  return (
    <div className="space-y-4 animate-fade-in">
      <div className="flex items-center gap-2">
        <div className="p-1.5 rounded-lg bg-[#16A34A]/10">
          <svg
            className="w-4 h-4 text-[#16A34A]"
            fill="none"
            stroke="currentColor"
            viewBox="0 0 24 24"
          >
            <path
              strokeLinecap="round"
              strokeLinejoin="round"
              strokeWidth={2}
              d="M9 12l2 2 4-4m6 2a9 9 0 11-18 0 9 9 0 0118 0z"
            />
          </svg>
        </div>
        <h3 className="text-base font-bold text-slate-100">
          Mensagem gerada
        </h3>
      </div>

      <div className="relative group">
        <div className="absolute -inset-0.5 bg-gradient-to-r from-[#38BDF8]/20 to-[#22C55E]/20 rounded-2xl blur opacity-50 group-hover:opacity-75 transition duration-300" />
        <div className="relative rounded-2xl border border-[#314158] bg-[#0D1728] p-5 shadow-sm">
          <pre className="whitespace-pre-wrap text-sm text-[#DCE7F5] font-[inherit] leading-relaxed break-words">
            {output}
          </pre>
        </div>
      </div>

      <div className="flex justify-end">
        <CopyButton text={output} />
      </div>
    </div>
  );
}
