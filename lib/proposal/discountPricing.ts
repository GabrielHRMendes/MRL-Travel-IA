import type { VisualProposalPrice } from "@/types/proposal";
import { formatCurrencyBRL, parseCurrencyInput } from "@/lib/currency";

export type DiscountPriceInput = {
  usedDiscountCoupon?: boolean;
  usedCouponDiscount?: boolean;
  hasDiscountCoupon?: boolean;
  couponCode?: string;
  dePrice?: unknown;
  porPrice?: unknown;
  originalPrice?: unknown;
  promotionalPrice?: unknown;
  originalTotal?: unknown;
  promotionalTotal?: unknown;
  valorOriginal?: unknown;
  valorDe?: unknown;
  valorPromocional?: unknown;
  valorPor?: unknown;
  valorTotalFinal?: unknown;
  totalPrice?: unknown;
  valorTotal?: unknown;
};

export type NormalizedDiscountPricing = {
  originalAmount: number | null;
  promotionalAmount: number | null;
  finalAmount: number | null;
  originalFormatted: string;
  promotionalFormatted: string;
  finalFormatted: string;
  usedDiscountCoupon: boolean;
  couponCode: string;
  showDiscountBlock: boolean;
};

function isMeaningful(value: unknown) {
  return value !== null && value !== undefined && String(value).trim() !== "";
}

function firstMeaningful(...values: unknown[]) {
  return values.find(isMeaningful);
}

export function parseCurrencyAmount(value: unknown): number | null {
  return parseCurrencyInput(value as string | number | null | undefined);
}

function formatPrice(value: unknown) {
  return formatCurrencyBRL(
    value as string | number | null | undefined
  );
}

export function normalizeProposalPricing(
  data: DiscountPriceInput
): NormalizedDiscountPricing {
  const originalSource = firstMeaningful(
    data.dePrice,
    data.originalPrice,
    data.originalTotal,
    data.valorOriginal,
    data.valorDe
  );
  const promotionalSource = firstMeaningful(
    data.porPrice,
    data.promotionalPrice,
    data.promotionalTotal,
    data.valorPromocional,
    data.valorPor,
    data.valorTotalFinal
  );
  const finalSource = firstMeaningful(
    promotionalSource,
    data.totalPrice,
    data.valorTotal
  );
  const originalAmount = parseCurrencyAmount(originalSource);
  const promotionalAmount = parseCurrencyAmount(promotionalSource);
  const finalAmount = parseCurrencyAmount(finalSource);
  const usedDiscountCoupon = Boolean(
    data.usedDiscountCoupon || data.usedCouponDiscount || data.hasDiscountCoupon
  );
  const showDiscountBlock =
    usedDiscountCoupon &&
    originalAmount !== null &&
    promotionalAmount !== null &&
    originalAmount > promotionalAmount;

  return {
    originalAmount,
    promotionalAmount,
    finalAmount,
    originalFormatted: formatPrice(originalSource),
    promotionalFormatted: formatPrice(promotionalSource),
    finalFormatted: formatPrice(finalSource),
    usedDiscountCoupon,
    couponCode: String(data.couponCode ?? "").trim(),
    showDiscountBlock,
  };
}

export function shouldShowDiscountBlock(data: DiscountPriceInput) {
  return normalizeProposalPricing(data).showDiscountBlock;
}

export function formatOriginalAndPromotionalValues(data: DiscountPriceInput) {
  const pricing = normalizeProposalPricing(data);

  return {
    original: pricing.originalFormatted,
    promotional: pricing.promotionalFormatted || pricing.finalFormatted,
  };
}

export function normalizeVisualProposalPrice(price: VisualProposalPrice) {
  return normalizeProposalPricing({
    usedDiscountCoupon:
      price.usedDiscountCoupon || price.usedCouponDiscount || price.hasDiscountCoupon,
    usedCouponDiscount: price.usedCouponDiscount,
    couponCode: price.couponCode,
    dePrice: price.dePrice,
    porPrice: price.porPrice,
    originalPrice: price.originalPrice,
    promotionalPrice: price.promotionalPrice,
    originalTotal: price.originalTotal,
    promotionalTotal:
      price.promotionalTotal ||
      (price.hasDiscountCoupon ? price.total : undefined),
    totalPrice: price.total,
  });
}
