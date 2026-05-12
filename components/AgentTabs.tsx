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
    <div className="flex gap-1 p-1 bg-white/60 backdrop-blur-sm rounded-2xl shadow-sm border border-slate-200/80">
      {agentIds.map((id) => {
        const agent = agents[id];
        const isActive = selectedAgentId === id;

        return (
          <button
            key={id}
            onClick={() => onSelectAgent(id)}
            className={`
              relative flex-1 px-6 py-3 rounded-xl text-sm font-semibold transition-all duration-300 ease-out
              ${
                isActive
                  ? "bg-gradient-to-r from-[#0B3D91] to-[#1a5bc4] text-white shadow-lg shadow-[#0B3D91]/25 scale-[1.02]"
                  : "text-[#344054] hover:bg-slate-100/80 hover:text-[#0B3D91]"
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
