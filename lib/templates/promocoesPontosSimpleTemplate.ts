import { PromotionPointsData } from "@/types/promocoesPontos";
import { generatePromocoesPontosStandardText } from "./promocoesPontosStandardTemplate";

export function generatePromocoesPontosSimpleText(
  data: PromotionPointsData
): string {
  return generatePromocoesPontosStandardText(data);
}
