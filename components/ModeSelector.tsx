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
      <label className="block text-sm font-semibold text-[#C7D2E1]">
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
                    ? "border-[#38BDF8] bg-[#123A68] text-white shadow-md shadow-[#38BDF8]/10 ring-2 ring-[#38BDF8]/20"
                    : "border-[#26364A] bg-[#0F1A2C] text-slate-300 hover:border-[#38BDF8]/60 hover:bg-[#172338]"
                }
              `}
            >
              <div className="flex items-center justify-center gap-2">
                <div
                  className={`w-4 h-4 rounded-full border-2 flex items-center justify-center transition-all duration-300 ${
                    isSelected ? "border-[#38BDF8]" : "border-[#52657D]"
                  }`}
                >
                  {isSelected && (
                    <div className="w-2 h-2 rounded-full bg-[#38BDF8] animate-scale-in" />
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
