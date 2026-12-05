"use client";

import { Info, LogOut, ShieldCheck, UserRoundX, type LucideIcon } from "lucide-react";
import { useLanguage, type TextKey } from "@/i18n/LanguageProvider";

// Privacy promises from PDR section 14. Each one must stay true in the product.
const CARDS: { icon: LucideIcon; title: TextKey; text: TextKey }[] = [
  { icon: UserRoundX, title: "safety_1_title", text: "safety_1_text" },
  { icon: ShieldCheck, title: "safety_2_title", text: "safety_2_text" },
  { icon: LogOut, title: "safety_3_title", text: "safety_3_text" },
];

export default function SafetyCards() {
  const { t } = useLanguage();

  return (
    <section id="safety" className="border-t border-line bg-surface-card px-4 py-16 lg:px-6">
      <div className="mx-auto flex max-w-6xl flex-col gap-8">
        <div className="reveal flex flex-col gap-2">
          <span className="text-[11px] font-semibold uppercase tracking-[0.11em] text-primary">{t("safety_eyebrow")}</span>
          <h2 className="font-headline text-[1.9rem] font-semibold leading-[1.16] text-ink lg:text-4xl">{t("safety_title")}</h2>
        </div>

        <div className="grid grid-cols-1 items-stretch gap-5 md:grid-cols-3">
          {CARDS.map((c, i) => (
            <div key={c.title} className="reveal group flex h-full flex-col gap-3 rounded-2xl border border-line bg-surface-low/50 p-6 shadow-sm transition-all duration-300 ease-out hover:-translate-y-1 hover:border-primary/40 hover:bg-surface-card hover:shadow-[0_16px_34px_-14px_rgba(150,52,38,0.2)]">
              <div className="flex items-center justify-between">
                <span aria-hidden="true" className="text-xs font-medium text-gold tabular-nums">
                  {String(i + 1).padStart(2, "0")}
                </span>
                <span className="flex h-9 w-9 items-center justify-center rounded-full bg-primary-soft/50 text-primary transition-colors duration-300 group-hover:bg-primary group-hover:text-on-primary">
                  <c.icon size={18} aria-hidden="true" />
                </span>
              </div>
              <h3 className="font-headline text-xl font-semibold leading-tight text-ink">{t(c.title)}</h3>
              <p className="text-[15px] leading-relaxed text-pretty text-ink-soft">{t(c.text)}</p>
            </div>
          ))}
        </div>

        {/* Honest limit: the PDR says never promise perfect anonymity. */}
        <p className="reveal flex items-start gap-2.5 rounded-xl border border-line bg-surface px-4 py-3 text-[15px] text-ink-soft">
          <Info size={18} aria-hidden="true" className="mt-0.5 shrink-0 text-gold" />
          <span>{t("safety_limit")}</span>
        </p>
      </div>
    </section>
  );
}
