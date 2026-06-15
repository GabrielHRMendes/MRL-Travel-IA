"use client";

import { AgentId } from "@/types/agent";
import { agents, agentIds } from "@/lib/agents";

interface AgentTabsProps {
  selectedAgentId: AgentId;
  onSelectAgent: (id: AgentId) => void;
}

export default function AgentTabs({
  selectedAgentId,
  onSelectAgent,
}: AgentTabsProps) {
  return (
    <div className="flex flex-wrap gap-1 rounded-2xl border border-[#26364A] bg-[#0B1628]/85 p-1 shadow-[0_12px_35px_rgba(0,0,0,0.22)] backdrop-blur-sm">
      {agentIds.map((id) => {
        const agent = agents[id];
        const isActive = selectedAgentId === id;

        return (
          <button
            key={id}
            onClick={() => onSelectAgent(id)}
            className={`
              relative min-w-[150px] flex-1 px-4 py-3 rounded-xl text-sm font-semibold transition-all duration-300 ease-out
              ${
                isActive
                  ? "border border-[#2EA7F0] bg-[#123A68] text-white shadow-lg shadow-[#38BDF8]/15 scale-[1.02]"
                  : "border border-transparent bg-[#0F1A2C] text-slate-300 hover:border-[#314158] hover:bg-[#172338] hover:text-[#38BDF8]"
              }
            `}
          >
            <span className="relative z-10 flex items-center justify-center gap-2">
              {id === "orcamento_viagem_whatsapp" ? (
                <svg
                  className="w-4 h-4"
                  fill="none"
                  stroke="currentColor"
                  viewBox="0 0 24 24"
                >
                  <path
                    strokeLinecap="round"
                    strokeLinejoin="round"
                    strokeWidth={2}
                    d="M9 12h6m-6 4h6m2 5H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z"
                  />
                </svg>
              ) : id === "hotel_do" ? (
                <svg
                  className="w-4 h-4"
                  fill="none"
                  stroke="currentColor"
                  viewBox="0 0 24 24"
                >
                  <path
                    strokeLinecap="round"
                    strokeLinejoin="round"
                    strokeWidth={2}
                    d="M3 21v-9a2 2 0 012-2h14a2 2 0 012 2v9M3 10l9-7 9 7M9 21v-6h6v6"
                  />
                </svg>
              ) : id === "especialista_emissoes_vip" ? (
                <svg
                  className="w-4 h-4"
                  fill="none"
                  stroke="currentColor"
                  viewBox="0 0 24 24"
                >
                  <path
                    strokeLinecap="round"
                    strokeLinejoin="round"
                    strokeWidth={2}
                    d="M10.5 6h9m-9 6h9m-9 6h9M4.5 6h.01M4.5 12h.01M4.5 18h.01"
                  />
                </svg>
              ) : id === "editor_promocoes_pontos" ? (
                <svg
                  className="w-4 h-4"
                  fill="none"
                  stroke="currentColor"
                  viewBox="0 0 24 24"
                >
                  <path
                    strokeLinecap="round"
                    strokeLinejoin="round"
                    strokeWidth={2}
                    d="M12 8c-2.21 0-4 1.12-4 2.5S9.79 13 12 13s4-1.12 4-2.5S14.21 8 12 8zm0 5v5m-7-7v6c0 2.21 3.13 4 7 4s7-1.79 7-4v-6M5 10.5C5 8.29 8.13 6.5 12 6.5s7 1.79 7 4"
                  />
                </svg>
              ) : id === "importar_bilhete_iddas" ? (
                <svg
                  className="w-4 h-4"
                  fill="none"
                  stroke="currentColor"
                  viewBox="0 0 24 24"
                >
                  <path
                    strokeLinecap="round"
                    strokeLinejoin="round"
                    strokeWidth={2}
                    d="M15 5v2m0 4v2m0 4v2M5 5h14a2 2 0 012 2v3a2 2 0 010 4v3a2 2 0 01-2 2H5a2 2 0 01-2-2v-3a2 2 0 010-4V7a2 2 0 012-2z"
                  />
                </svg>
              ) : (
                <svg
                  className="w-4 h-4"
                  fill="none"
                  stroke="currentColor"
                  viewBox="0 0 24 24"
                >
                  <path
                    strokeLinecap="round"
                    strokeLinejoin="round"
                    strokeWidth={2}
                    d="M9 12l2 2 4-4m5.618-4.016A11.955 11.955 0 0112 2.944a11.955 11.955 0 01-8.618 3.04A12.02 12.02 0 003 9c0 5.591 3.824 10.29 9 11.622 5.176-1.332 9-6.03 9-11.622 0-1.042-.133-2.052-.382-3.016z"
                  />
                </svg>
              )}
              {agent.label}
            </span>
          </button>
        );
      })}
    </div>
  );
}
