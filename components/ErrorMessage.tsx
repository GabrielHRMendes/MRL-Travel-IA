"use client";

interface ErrorMessageProps {
  error: string;
}

export default function ErrorMessage({ error }: ErrorMessageProps) {
  if (!error) return null;

  return (
    <div className="flex animate-fade-in items-start gap-3 rounded-2xl border border-red-400/30 bg-red-500/10 p-4">
      <div className="mt-0.5 rounded-lg bg-red-500/10 p-1">
        <svg
          className="h-4 w-4 text-red-300"
          fill="none"
          stroke="currentColor"
          viewBox="0 0 24 24"
        >
          <path
            strokeLinecap="round"
            strokeLinejoin="round"
            strokeWidth={2}
            d="M12 8v4m0 4h.01M21 12a9 9 0 11-18 0 9 9 0 0118 0z"
          />
        </svg>
      </div>
      <p className="text-sm font-medium leading-relaxed text-red-300">
        {error}
      </p>
    </div>
  );
}
