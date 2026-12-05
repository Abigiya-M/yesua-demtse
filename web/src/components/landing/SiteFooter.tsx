"use client";

import Link from "next/link";
import { useLanguage, type TextKey } from "@/i18n/LanguageProvider";
import Logo from "./Logo";
import TiletBorder from "./TiletBorder";

const TOOLS: { href: string; label: TextKey }[] = [
  { href: "/help", label: "help_1_title" },
  { href: "/rights", label: "help_2_title" },
  { href: "/shelter", label: "help_3_title" },
  { href: "/volunteer", label: "help_4_title" },
];

export default function SiteFooter() {
  const { t } = useLanguage();
  const heading = "text-[11px] font-semibold uppercase tracking-[0.11em] text-gold-light";
  const link = "text-[15px] text-cream underline-offset-4 hover:text-surface hover:underline";

  return (
    <>
      <TiletBorder />
      <footer className="bg-ink px-4 py-12 text-cream lg:px-6">
        <div className="mx-auto grid max-w-6xl grid-cols-1 gap-8 md:grid-cols-12">
          <div className="flex flex-col gap-3 md:col-span-5">
            <div className="flex items-center gap-2.5">
              <span className="flex h-8 w-8 items-center justify-center rounded-full border border-gold-light text-gold-light">
                <Logo size={18} />
              </span>
              <span className="font-headline text-[1.4rem] font-semibold text-surface">{t("brand")}</span>
            </div>
            <p className="max-w-sm text-[15px]">{t("footer_about")}</p>
          </div>

          <nav aria-label={t("footer_tools")} className="flex flex-col gap-2.5 md:col-span-3">
            <span className={heading}>{t("footer_tools")}</span>
            {TOOLS.map((l) => (
              <Link key={l.href} href={l.href} className={link}>
                {t(l.label)}
              </Link>
            ))}
          </nav>

          <div className="flex flex-col gap-2.5 md:col-span-4">
            <span className={heading}>{t("footer_trust")}</span>
            <Link href="/settings" className={link}>
              {t("footer_settings")}
            </Link>
            <p className="text-[15px]">{t("footer_disclaimer")}</p>
            <p className="text-[15px]">{t("footer_demo")}</p>
          </div>
        </div>
      </footer>
    </>
  );
}
