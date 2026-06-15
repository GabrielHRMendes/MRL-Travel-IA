import { BadgeCheck, CreditCard } from "lucide-react";
import type { VisualProposalPrice } from "@/types/proposal";
import { normalizeVisualProposalPrice } from "@/lib/proposal/discountPricing";

type Props = {
  price: VisualProposalPrice;
};

export default function PriceSection({ price }: Props) {
  const pricing = normalizeVisualProposalPrice(price);
  const showDiscount = pricing.showDiscountBlock;
  const total = price.total || pricing.finalFormatted;
  const promotionalTotal = pricing.promotionalFormatted || total;

  return (
    <section className="overflow-hidden rounded-2xl border border-[#16A34A]/20 bg-[#052B63] shadow-sm">
      <div className="grid grid-cols-[1.1fr_1fr]">
        <div className="bg-[#16A34A] px-5 py-5 text-white">
          <div className="flex items-center gap-2 text-sm font-black uppercase tracking-normal text-white/85">
            <BadgeCheck className="h-5 w-5" strokeWidth={2.2} />
            <span>{showDiscount ? "VALOR PROMOCIONAL" : "VALOR TOTAL"}</span>
          </div>
          <p className="mt-2 text-2xl font-black leading-tight tracking-normal">
            {total}
          </p>
          <p className="mt-2 text-sm font-bold text-white/90">
            Total da reserva
          </p>
        </div>

        <div className="px-5 py-5 text-white">
          {showDiscount && (
            <div>
              <p className="text-[11px] font-black uppercase tracking-normal text-blue-100">
                {price.promotionLabel || "Cupom de desconto aplicado"}
              </p>
              <p className="mt-2 text-sm font-bold text-white/85">
                De: <span className="line-through">{pricing.originalFormatted}</span>
              </p>
              <p className="mt-1 text-sm font-black text-white">
                Por: {promotionalTotal}
              </p>
            </div>
          )}
          {price.cashLabel && (
            <p className={`${showDiscount ? "mt-3" : ""} text-[11px] font-black uppercase tracking-normal text-blue-100`}>
              {price.cashLabel}
            </p>
          )}
          {price.installments && (
            <div className="mt-4">
              <div className="flex items-center gap-2 text-xs font-black uppercase tracking-normal text-blue-100">
                <CreditCard className="h-4 w-4" strokeWidth={2.2} />
                <span>{price.cardLabel || "Cartão"}</span>
              </div>
              <p className="mt-1 text-lg font-black leading-tight">
                {price.installments}
              </p>
            </div>
          )}
          {price.pricePerPersonLabel && (
            <div className="mt-4 rounded-xl border border-white/15 bg-white/10 p-3">
              <p className="text-[11px] font-black uppercase tracking-normal text-blue-100">
                Valor por pessoa
              </p>
              <p className="mt-1 text-xl font-black leading-tight">
                {price.pricePerPersonLabel}
              </p>
              {price.payingPassengers !== undefined && (
                <p className="mt-1 text-xs font-bold text-white/85">
                  Base: {price.payingPassengers} pagante
                  {price.payingPassengers === 1 ? "" : "s"}
                </p>
              )}
              {price.passengerBreakdownLabel && (
                <p className="mt-1 text-[11px] font-semibold leading-snug text-white/75">
                  {price.passengerBreakdownLabel}
                </p>
              )}
            </div>
          )}
        </div>
      </div>
    </section>
  );
}
