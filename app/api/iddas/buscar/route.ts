import { NextRequest, NextResponse } from "next/server";
import type { IddasBuscarPayload, IddasBuscarResponse } from "@/types/iddas";

export const dynamic = "force-dynamic";

const IDDAS_TIMEOUT_MS = 30000;

async function fetchWithTimeout(url: string, options: RequestInit) {
  const controller = new AbortController();
  const timeout = setTimeout(() => controller.abort(), IDDAS_TIMEOUT_MS);

  try {
    return await fetch(url, {
      ...options,
      signal: controller.signal,
    });
  } finally {
    clearTimeout(timeout);
  }
}

function validatePayload(body: Partial<IddasBuscarPayload>) {
  const url = String(body.url || "").trim();
  const company = String(body.company || "MRL TRAVEL").trim() || "MRL TRAVEL";

  try {
    const parsed = new URL(url);
    if (!["http:", "https:"].includes(parsed.protocol)) {
      return { error: "Informe uma URL http/https valida." };
    }
  } catch {
    return { error: "Informe o link da reserva IDDAS." };
  }

  return {
    payload: { url, company } satisfies IddasBuscarPayload,
  };
}

export async function POST(request: NextRequest) {
  try {
    const body = (await request.json()) as Partial<IddasBuscarPayload>;
    const validation = validatePayload(body);

    if (validation.error || !validation.payload) {
      return NextResponse.json(
        { success: false, error: validation.error },
        { status: 400 }
      );
    }

    const extractorUrl = process.env.EXTRACTOR_URL || "http://localhost:8000";
    const response = await fetchWithTimeout(`${extractorUrl}/iddas/buscar`, {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
      },
      body: JSON.stringify(validation.payload),
    });

    const result = (await response.json()) as IddasBuscarResponse;

    if (!response.ok || !result.success) {
      return NextResponse.json(
        {
          success: false,
          error: result.error || "Nao foi possivel extrair a reserva IDDAS.",
          warning: result.warning || null,
          data: result.data,
        },
        { status: response.ok ? 422 : response.status }
      );
    }

    return NextResponse.json(result);
  } catch (error) {
    const message =
      error instanceof DOMException && error.name === "AbortError"
        ? "O servidor demorou para responder. Tente novamente."
        : error instanceof TypeError
          ? "Nao foi possivel conectar. Verifique sua conexao."
          : "Nao foi possivel extrair a reserva IDDAS.";

    return NextResponse.json({ success: false, error: message }, { status: 502 });
  }
}
