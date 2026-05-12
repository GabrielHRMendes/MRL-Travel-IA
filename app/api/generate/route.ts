import { NextRequest, NextResponse } from "next/server";
import { isValidAgentId } from "@/lib/agents";
import {
  generateBudgetMessage,
  validateBudgetData,
} from "@/lib/templates/budgetTemplate";
import {
  generateCheckinMessage,
  validateCheckinData,
} from "@/lib/templates/checkinTemplate";
import {
  generateHotelDoMessage,
  validateHotelDoData,
} from "@/lib/templates/hotelDoTemplate";
import type { BudgetData } from "@/types/budget";
import type { CheckinData } from "@/types/checkin";
import type { HotelDoData } from "@/types/hotelDo";

export const dynamic = "force-dynamic";

export async function POST(request: NextRequest) {
  try {
    const body = await request.json();
    const { agent_id, data } = body;

    if (!agent_id || !isValidAgentId(agent_id)) {
      return NextResponse.json(
        { success: false, error: "Modulo invalido." },
        { status: 400 }
      );
    }

    if (!data) {
      return NextResponse.json(
        { success: false, error: "Dados nao fornecidos." },
        { status: 400 }
      );
    }

    let output: string;

    if (agent_id === "orcamento_viagem_whatsapp") {
      const budgetData = data as BudgetData;
      const validationError = validateBudgetData(budgetData);

      if (validationError) {
        return NextResponse.json(
          { success: false, error: validationError },
          { status: 400 }
        );
      }

      output = generateBudgetMessage(budgetData);
    } else if (agent_id === "hotel_do") {
      const hotelDoData = data as HotelDoData;
      const validationError = validateHotelDoData(hotelDoData);

      if (validationError) {
        return NextResponse.json(
          { success: false, error: validationError },
          { status: 400 }
        );
      }

      output = generateHotelDoMessage(hotelDoData);
    } else {
      const checkinData = data as CheckinData;
      const validationError = validateCheckinData(checkinData);

      if (validationError) {
        return NextResponse.json(
          { success: false, error: validationError },
          { status: 400 }
        );
      }

      output = generateCheckinMessage(checkinData);
    }

    return NextResponse.json({ success: true, output });
  } catch (error) {
    console.error("Error in /api/generate:", error);
    const msg =
      error instanceof Error ? error.message : "Nao foi possivel gerar a mensagem.";

    return NextResponse.json({ success: false, error: msg }, { status: 500 });
  }
}
