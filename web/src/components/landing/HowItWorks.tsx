"use client";

import { BookOpen, HeartHandshake, MessageCircle, type LucideIcon } from "lucide-react";
import { useLanguage, type TextKey } from "@/i18n/LanguageProvider";
import SectionHeading from "./SectionHeading";

const STEPS: { icon: LucideIcon; label: TextKey; title: TextKey; text: TextKey }[] = [
  { icon: MessageCircle, label: "how_1_label", title: "how_1_title", text: "how_1_text" },
  { icon: BookOpen, label: "how_2_label", title: "how_2_title", text: "how_2_text" },
  { icon: HeartHandshake, label: "how_3_label", title: "how_3_title", text: "how_3_text" },
];

export default function HowItWorks() {
  const { t } = useLanguage();

  return (
    <section id="how" className="border-t border-line bg-surface-low py-16 lg:py-24">
      <div className="mx-auto flex max-w-7xl flex-col gap-10 px-4 lg:gap-14 lg:px-10">
        <SectionHeading eyebrow={t("how_eyebrow")} title={t("how_title")} />

        <ol className="grid grid-cols-1 gap-6 md:grid-cols-3">
          {STEPS.map((s, i) => (
            <li
              key={s.title}
              className="flex flex-col gap-4 rounded-lg border border-line bg-surface-card p-7 shadow-[0_6px_20px_-6px_rgba(48,35,31,0.08)]"
            >
              <div className="flex items-center justify-between">
                <span className="text-sm font-semibold uppercase tracking-wide text-primary">
                  {String(i + 1).padStart(2, "0")} — {t(s.label)}
                </span>
                <span className="flex h-10 w-10 items-center justify-center rounded border border-line bg-cream text-primary">
                  <s.icon size={20} aria-hidden="true" />
                </span>
              </div>
              <h3 className="font-headline text-[1.75rem] font-semibold leading-tight text-ink">{t(s.title)}</h3>
              <p className="text-pretty text-ink-soft">{t(s.text)}</p>
            </li>
          ))}
        </ol>
      </div>
    </section>
  );
}
