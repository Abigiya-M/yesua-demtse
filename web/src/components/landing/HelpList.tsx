"use client";

import Link from "next/link";
import { ArrowRight, HandHeart, House, Phone, Scale, UsersRound, type LucideIcon } from "lucide-react";
import { useLanguage, type TextKey } from "@/i18n/LanguageProvider";
import { trackPointer } from "@/lib/pointer";

// The five actions of the Start screen (PDR 12.1), in the PDR order.
const ITEMS: { href: string; icon: LucideIcon; title: TextKey; text: TextKey }[] = [
  { href: "/help", icon: Phone, title: "help_1_title", text: "help_1_text" },
  { href: "/rights", icon: Scale, title: "help_2_title", text: "help_2_text" },
  { href: "/shelter", icon: House, title: "help_3_title", text: "help_3_text" },
  { href: "/volunteer", icon: HandHeart, title: "help_4_title", text: "help_4_text" },
  { href: "/chat", icon: UsersRound, title: "help_5_title", text: "help_5_text" },
];

export default function HelpList() {
  const { t } = useLanguage();

  return (
    <section id="help" className="bg-surface-card px-4 py-16 sm:px-6 lg:px-10 lg:py-20">
      <div className="mx-auto flex max-w-[88rem] flex-col gap-10">
        <div className="reveal flex flex-col gap-2">
          <span className="text-[11px] font-semibold uppercase tracking-[0.11em] text-primary">{t("help_eyebrow")}</span>
          <h2 className="font-headline text-[2rem] font-semibold leading-[1.12] tracking-tight text-balance text-ink lg:text-5xl">
            {t("help_title")}
          </h2>
        </div>

        <ul className="flex flex-col gap-3">
          {ITEMS.map((item, i) => (
            <li key={item.title} className="reveal">
              <Link
                href={item.href}
                onMouseMove={trackPointer}
                className="spotlight group grid grid-cols-1 items-center gap-3 rounded-xl border border-line bg-surface-low/60 px-5 py-5 transition-all duration-200 ease-out hover:-translate-y-0.5 hover:border-primary/50 hover:bg-surface-card hover:shadow-[0_12px_28px_-10px_rgba(150,52,38,0.2)] active:translate-y-0 active:scale-[0.995] md:grid-cols-12 md:gap-4"
              >
                <div className="flex items-center gap-3.5 md:col-span-5">
                  <span className="flex h-11 w-11 shrink-0 items-center justify-center rounded-full bg-primary-soft/50 text-primary transition-all duration-300 group-hover:scale-110 group-hover:rotate-[-6deg] group-hover:bg-primary group-hover:text-on-primary">
                    <item.icon size={20} aria-hidden="true" />
                  </span>
                  <span className="flex items-baseline gap-2.5">
                    <span aria-hidden="true" className="text-xs font-medium text-gold tabular-nums">
                      {String(i + 1).padStart(2, "0")}
                    </span>
                    <span className="font-headline text-[1.4rem] font-semibold leading-tight text-ink transition-colors duration-200 group-hover:text-primary">{t(item.title)}</span>
                  </span>
                </div>
                <p className="leading-relaxed text-ink-soft md:col-span-5">{t(item.text)}</p>
                <span className="inline-flex items-center gap-1.5 text-sm font-semibold text-primary transition-transform duration-200 group-hover:translate-x-1.5 md:col-span-2 md:justify-end">
                  {t("open")}
                  <ArrowRight size={16} aria-hidden="true" />
                </span>
              </Link>
            </li>
          ))}
        </ul>
      </div>
    </section>
  );
}
