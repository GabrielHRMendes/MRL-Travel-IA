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
      <header className="relative overflow-hidden border-b border-[#26364A] bg-[#0B1628]/95 shadow-[0_18px_45px_rgba(0,0,0,0.28)]">
        <div className="absolute inset-0 bg-[radial-gradient(circle_at_18%_0%,rgba(56,189,248,0.18),transparent_32%),linear-gradient(180deg,rgba(11,22,40,0.96),rgba(7,17,31,0.96))]" />
        <div className="absolute inset-0 bg-[url('data:image/svg+xml;base64,PHN2ZyB3aWR0aD0iNjAiIGhlaWdodD0iNjAiIHZpZXdCb3g9IjAgMCA2MCA2MCIgeG1sbnM9Imh0dHA6Ly93d3cudzMub3JnLzIwMDAvc3ZnIj48ZyBmaWxsPSJub25lIiBmaWxsLXJ1bGU9ImV2ZW5vZGQiPjxnIGZpbGw9IiNmZmYiIGZpbGwtb3BhY2l0eT0iMC4wMyI+PHBhdGggZD0iTTM2IDM0djItSDJ2LTJoMzR6bTAtMzB2Mkgydi0yaDM0ek0yIDBoMnYySDJWMHptNiAwaDJ2Mkg4VjB6bTYgMGgydjJoLTJWMHptNiAwaDJ2MmgtMlYwem02IDBoMnYyaC0yVjB6bTYgMGgydjJoLTJWMHoiLz48L2c+PC9nPjwvc3ZnPg==')] opacity-40" />

        <div className="relative mx-auto max-w-4xl px-4 py-8 sm:px-6 sm:py-12">
          <div className="flex items-center gap-4">
            <div className="flex h-12 w-12 flex-shrink-0 items-center justify-center rounded-2xl border border-[#38BDF8]/25 bg-[#38BDF8]/12 shadow-lg shadow-[#38BDF8]/10 backdrop-blur-sm sm:h-14 sm:w-14">
              <svg
                className="h-7 w-7 text-[#38BDF8] sm:h-8 sm:w-8"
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
              <h1 className="text-2xl font-extrabold tracking-tight text-slate-50 sm:text-3xl">
                MRL Travel IA
              </h1>
              <p className="mt-0.5 text-sm font-medium text-[#C7D2E1] sm:text-base">
                Extração inteligente para orçamentos, check-in e viagens
              </p>
            </div>
          </div>
        </div>

      </header>

      <main className="mx-auto max-w-7xl px-4 pb-16 pt-8 sm:px-6">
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

      <footer className="border-t border-[#26364A] bg-[#0B1628]/80 backdrop-blur-sm">
        <div className="mx-auto max-w-4xl px-4 py-6 sm:px-6">
          <p className="text-center text-xs text-[#93A4B8]">
            © 2026 MRL Travel — Plataforma interna
          </p>
        </div>
      </footer>
    </div>
  );
}
