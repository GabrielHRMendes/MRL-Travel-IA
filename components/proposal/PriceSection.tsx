import { BadgeCheck, CreditCard } from "lucide-react";
import type { VisualProposalPrice } from "@/types/proposal";

type Props = {
  price: VisualProposalPrice;
};

export default function PriceSection({ price }: Props) {
  return (
    <section className="overflow-hidden rounded-2xl border border-[#16A34A]/20 bg-[#052B63] shadow-sm">
      <div className="grid grid-cols-[1.1fr_1fr]">
        <div className="bg-[#16A34A] px-5 py-5 text-white">
          <div className="flex items-center gap-2 text-sm font-black uppercase tracking-normal text-white/85">
            <BadgeCheck className="h-5 w-5" strokeWidth={2.2} />
            <span>VALOR TOTAL</span>
          </div>
          <p className="mt-2 text-2xl font-black leading-tight tracking-normal">
            {price.total}
          </p>
          <p className="mt-2 text-sm font-bold text-white/90">
            Total da reserva
          </p>
        </div>

        <div className="px-5 py-5 text-white">
          {price.cashLabel && (
            <p className="text-[11px] font-black uppercase tracking-normal text-blue-100">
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
        </div>
      </div>
    </section>
  );
}
