"use client";

import Link from "next/link";
import { ArrowRight, HeartHandshake, House, LifeBuoy, Scale, Users, type LucideIcon } from "lucide-react";
import { useLanguage, type TextKey } from "@/i18n/LanguageProvider";
import SectionHeading from "./SectionHeading";

// The five actions of the Start screen (PDR 12.1), in the PDR order.
const ITEMS: { href: string; icon: LucideIcon; title: TextKey; text: TextKey }[] = [
  { href: "/help", icon: LifeBuoy, title: "help_1_title", text: "help_1_text" },
  { href: "/rights", icon: Scale, title: "help_2_title", text: "help_2_text" },
  { href: "/shelter", icon: House, title: "help_3_title", text: "help_3_text" },
  { href: "/volunteer", icon: HeartHandshake, title: "help_4_title", text: "help_4_text" },
  { href: "/chat", icon: Users, title: "help_5_title", text: "help_5_text" },
];

export default function HelpList() {
  const { t } = useLanguage();

  return (
    <section id="help" className="bg-surface py-16 lg:py-24">
      <div className="mx-auto flex max-w-7xl flex-col gap-10 px-4 lg:gap-14 lg:px-10">
        <SectionHeading eyebrow={t("help_eyebrow")} title={t("help_title")} />

        <ul className="flex flex-col divide-y divide-line border-y border-line">
          {ITEMS.map((item, i) => (
            <li key={item.href + item.title}>
              <Link
                href={item.href}
                className="group -mx-2 grid grid-cols-1 items-center gap-4 rounded-lg px-2 py-7 lg:-mx-5 transition-colors hover:bg-surface-low lg:grid-cols-12 lg:gap-6 lg:px-5"
              >
                <div className="flex items-center gap-4 lg:col-span-5">
                  <span className="flex h-12 w-12 shrink-0 items-center justify-center rounded-md border border-line bg-cream text-primary transition-colors group-hover:border-primary group-hover:bg-primary group-hover:text-on-primary">
                    <item.icon size={22} aria-hidden="true" />
                  </span>
                  <span className="flex items-baseline gap-3">
                    <span aria-hidden="true" className="font-headline text-2xl font-semibold text-gold">
                      {String(i + 1).padStart(2, "0")}
                    </span>
                    <span className="font-headline text-[1.75rem] font-semibold leading-tight text-ink transition-colors group-hover:text-primary lg:text-[2rem]">
                      {t(item.title)}
                    </span>
                  </span>
                </div>
                <p className="text-pretty text-ink-soft lg:col-span-5">{t(item.text)}</p>
                <span className="inline-flex items-center gap-1.5 text-[15px] font-semibold text-primary lg:col-span-2 lg:justify-end">
                  {t("open")}
                  <ArrowRight size={18} aria-hidden="true" className="transition-transform group-hover:translate-x-0.5" />
                </span>
              </Link>
            </li>
          ))}
        </ul>
      </div>
    </section>
  );
}
