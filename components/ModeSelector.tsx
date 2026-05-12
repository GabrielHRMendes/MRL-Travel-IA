"use client";

interface ModeSelectorProps {
  modes: string[];
  selectedMode: string | undefined;
  onSelectMode: (mode: string) => void;
}

export default function ModeSelector({
  modes,
  selectedMode,
  onSelectMode,
}: ModeSelectorProps) {
  return (
    <div className="space-y-2">
      <label className="block text-sm font-semibold text-[#344054]">
        Tipo de atendimento
      </label>
      <div className="flex gap-3">
        {modes.map((mode) => {
          const isSelected = selectedMode === mode;
          return (
            <button
              key={mode}
              type="button"
              onClick={() => onSelectMode(mode)}
              className={`
                flex-1 py-3 px-4 rounded-xl text-sm font-semibold border-2 transition-all duration-300 ease-out
                ${
                  isSelected
                    ? "border-[#0B3D91] bg-[#0B3D91]/5 text-[#0B3D91] shadow-md shadow-[#0B3D91]/10 ring-2 ring-[#0B3D91]/20"
                    : "border-slate-200 bg-white text-[#344054] hover:border-[#0B3D91]/40 hover:bg-[#EAF2FF]/50"
                }
              `}
            >
              <div className="flex items-center justify-center gap-2">
                <div
                  className={`w-4 h-4 rounded-full border-2 flex items-center justify-center transition-all duration-300 ${
                    isSelected ? "border-[#0B3D91]" : "border-slate-300"
                  }`}
                >
                  {isSelected && (
                    <div className="w-2 h-2 rounded-full bg-[#0B3D91] animate-scale-in" />
                  )}
                </div>
                {mode}
              </div>
            </button>
          );
        })}
      </div>
    </div>
  );
}
