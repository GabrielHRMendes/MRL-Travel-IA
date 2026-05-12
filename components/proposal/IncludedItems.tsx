import { CheckCircle2 } from "lucide-react";

type Props = {
  items: string[];
};

export default function IncludedItems({ items }: Props) {
  if (items.length === 0) {
    return null;
  }

  return (
    <section className="rounded-2xl border border-slate-200 bg-[#F8FAFC] p-4">
      <div className="mb-3 flex items-center gap-2.5">
        <CheckCircle2 className="h-5 w-5 text-[#16A34A]" strokeWidth={2.2} />
        <h3 className="text-base font-black tracking-normal text-slate-950">
          O QUE ESTÁ INCLUSO
        </h3>
      </div>

      <div className="grid grid-cols-2 gap-2">
        {items.slice(0, 10).map((item) => (
          <div
            className="flex min-h-10 items-center gap-2 rounded-xl bg-white px-3 py-2 text-[12px] font-bold leading-snug text-slate-700 shadow-sm"
            key={item}
          >
            <span className="flex h-5 w-5 shrink-0 items-center justify-center rounded-full bg-[#16A34A] text-white">
              <CheckCircle2 className="h-3 w-3" strokeWidth={2.8} />
            </span>
            <span className="line-clamp-2">{item}</span>
          </div>
        ))}
      </div>
    </section>
  );
}
