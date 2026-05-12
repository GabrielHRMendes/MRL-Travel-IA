"use client";

import { useState } from "react";
import { AgentId } from "@/types/agent";
import { agents } from "@/lib/agents";
import AgentTabs from "@/components/AgentTabs";
import AgentForm from "@/components/AgentForm";

export default function Home() {
  const [selectedAgentId, setSelectedAgentId] = useState<AgentId>(
    "orcamento_viagem_whatsapp"
  );

  const selectedAgent = agents[selectedAgentId];

  return (
    <div className="min-h-screen bg-mesh">
      <header className="relative overflow-hidden">
        <div className="absolute inset-0 bg-gradient-to-br from-[#0B3D91] via-[#0d4aa8] to-[#1a5bc4]" />
        <div className="absolute inset-0 bg-[url('data:image/svg+xml;base64,PHN2ZyB3aWR0aD0iNjAiIGhlaWdodD0iNjAiIHZpZXdCb3g9IjAgMCA2MCA2MCIgeG1sbnM9Imh0dHA6Ly93d3cudzMub3JnLzIwMDAvc3ZnIj48ZyBmaWxsPSJub25lIiBmaWxsLXJ1bGU9ImV2ZW5vZGQiPjxnIGZpbGw9IiNmZmYiIGZpbGwtb3BhY2l0eT0iMC4wMyI+PHBhdGggZD0iTTM2IDM0djItSDJ2LTJoMzR6bTAtMzB2Mkgydi0yaDM0ek0yIDBoMnYySDJWMHptNiAwaDJ2Mkg4VjB6bTYgMGgydjJoLTJWMHptNiAwaDJ2MmgtMlYwem02IDBoMnYyaC0yVjB6bTYgMGgydjJoLTJWMHoiLz48L2c+PC9nPjwvc3ZnPg==')] opacity-50" />

        <div className="relative max-w-4xl mx-auto px-4 sm:px-6 py-8 sm:py-12">
          <div className="flex items-center gap-4">
            <div className="flex-shrink-0 w-12 h-12 sm:w-14 sm:h-14 rounded-2xl bg-white/15 backdrop-blur-sm flex items-center justify-center border border-white/20 shadow-lg">
              <svg
                className="w-7 h-7 sm:w-8 sm:h-8 text-white"
                fill="none"
                stroke="currentColor"
                viewBox="0 0 24 24"
              >
                <path
                  strokeLinecap="round"
                  strokeLinejoin="round"
                  strokeWidth={1.5}
                  d="M12 19l9 2-9-18-9 18 9-2zm0 0v-8"
                />
              </svg>
            </div>

            <div>
              <h1 className="text-2xl sm:text-3xl font-extrabold text-white tracking-tight">
                MRL Travel IA
              </h1>
              <p className="text-sm sm:text-base text-blue-200/90 font-medium mt-0.5">
                Extração inteligente para orçamentos, check-in e viagens
              </p>
            </div>
          </div>
        </div>

        <div className="absolute bottom-0 left-0 right-0">
          <svg
            viewBox="0 0 1440 48"
            fill="none"
            className="w-full h-8 sm:h-12"
            preserveAspectRatio="none"
          >
            <path
              d="M0 48h1440V24C1320 8 1200 0 1080 4 960 8 840 24 720 28 600 32 480 24 360 20 240 16 120 16 60 20L0 24v24z"
              fill="#F7F8FA"
            />
          </svg>
        </div>
      </header>

      <main className="mx-auto max-w-7xl px-4 pb-16 -mt-2 sm:px-6">
        <div className="mb-8 animate-slide-up">
          <AgentTabs
            selectedAgentId={selectedAgentId}
            onSelectAgent={setSelectedAgentId}
          />
        </div>

        <div
          key={selectedAgentId}
          className="animate-slide-up"
          style={{ animationDelay: "0.1s" }}
        >
          <AgentForm agent={selectedAgent} />
        </div>
      </main>

      <footer className="border-t border-slate-200/80 bg-white/50 backdrop-blur-sm">
        <div className="max-w-4xl mx-auto px-4 sm:px-6 py-6">
          <p className="text-xs text-slate-400 text-center">
            © 2026 MRL Travel — Plataforma interna
          </p>
        </div>
      </footer>
    </div>
  );
}
