"use client";

import { Info, LogOut, ShieldCheck, UserX, type LucideIcon } from "lucide-react";
import { useLanguage, type TextKey } from "@/i18n/LanguageProvider";
import SectionHeading from "./SectionHeading";

// Privacy promises from PDR section 14. Each one must stay true in the product.
const CARDS: { icon: LucideIcon; title: TextKey; text: TextKey }[] = [
  { icon: UserX, title: "safety_1_title", text: "safety_1_text" },
  { icon: ShieldCheck, title: "safety_2_title", text: "safety_2_text" },
  { icon: LogOut, title: "safety_3_title", text: "safety_3_text" },
];

export default function SafetyCards() {
  const { t } = useLanguage();

  return (
    <section id="safety" className="bg-surface py-16 lg:py-24">
      <div className="mx-auto flex max-w-7xl flex-col gap-10 px-4 lg:gap-14 lg:px-10">
        <SectionHeading eyebrow={t("safety_eyebrow")} title={t("safety_title")} />

        <div className="grid grid-cols-1 gap-6 md:grid-cols-3">
          {CARDS.map((c, i) => (
            <div
              key={c.title}
              className="flex flex-col gap-4 rounded-lg border border-line bg-surface-card p-7 shadow-[0_6px_20px_-6px_rgba(48,35,31,0.08)]"
            >
              <div className="flex items-center justify-between">
                <span aria-hidden="true" className="text-sm font-medium tracking-wide text-gold">
                  {String(i + 1).padStart(2, "0")}
                </span>
                <c.icon size={24} aria-hidden="true" className="text-primary" />
              </div>
              <h3 className="font-headline text-[1.75rem] font-semibold leading-tight text-ink">{t(c.title)}</h3>
              <p className="text-pretty text-ink-soft">{t(c.text)}</p>
            </div>
          ))}
        </div>

        {/* Honest limit: the PDR says never promise perfect anonymity. */}
        <p className="flex items-start gap-3 rounded-lg border border-line bg-surface-low p-5 text-ink">
          <Info size={20} aria-hidden="true" className="mt-1 shrink-0 text-gold" />
          <span>{t("safety_limit")}</span>
        </p>
      </div>
    </section>
  );
}
