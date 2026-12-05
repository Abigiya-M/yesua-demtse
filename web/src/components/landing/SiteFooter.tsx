"use client";

import Link from "next/link";
import { useLanguage, type TextKey } from "@/i18n/LanguageProvider";
import LanguageSwitch from "@/components/LanguageSwitch";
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
  const heading = "text-xs font-semibold uppercase tracking-[0.12em] text-gold-light";
  const link = "text-[15px] text-cream underline-offset-4 hover:text-on-primary hover:underline";

  return (
    <footer className="bg-charcoal text-cream">
      <TiletBorder />
      <div className="mx-auto grid max-w-7xl grid-cols-1 gap-10 px-4 py-14 md:grid-cols-12 lg:px-10">
        <div className="flex flex-col gap-4 md:col-span-5">
          <div className="flex items-center gap-3">
            <Logo size={24} className="text-primary-hover" />
            <span className="font-headline text-2xl font-semibold text-surface">{t("brand")}</span>
          </div>
          <p className="max-w-xs text-[15px]">{t("footer_about")}</p>
        </div>

        <nav aria-label={t("footer_tools")} className="flex flex-col gap-3 md:col-span-3">
          <span className={heading}>{t("footer_tools")}</span>
          {TOOLS.map((l) => (
            <Link key={l.href} href={l.href} className={link}>
              {t(l.label)}
            </Link>
          ))}
        </nav>

        <div className="flex flex-col gap-3 md:col-span-4">
          <span className={heading}>{t("footer_trust")}</span>
          <Link href="/settings" className={link}>
            {t("footer_settings")}
          </Link>
          <p className="text-[15px]">{t("footer_disclaimer")}</p>
          <p className="text-[15px] text-rose">{t("footer_demo")}</p>
          <div className="pt-2">
            <LanguageSwitch tone="dark" />
          </div>
        </div>
      </div>
    </footer>
  );
}
