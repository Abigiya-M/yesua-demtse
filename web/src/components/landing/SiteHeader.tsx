"use client";

import Link from "next/link";
import { useLanguage } from "@/i18n/LanguageProvider";
import LanguageSwitch from "@/components/LanguageSwitch";
import Logo from "./Logo";

export default function SiteHeader() {
  const { t } = useLanguage();

  const links = [
    { href: "#help", label: t("nav_help") },
    { href: "#safety", label: t("nav_safety") },
  ];

  return (
    <header className="border-b border-line bg-surface-card/95 backdrop-blur-md lg:sticky lg:top-12 lg:z-30">
      <div className="mx-auto flex max-w-6xl items-center justify-between gap-4 px-4 py-3.5 lg:px-6">
        <Link href="/" className="group flex items-center gap-2.5 text-ink">
          <span className="flex h-9 w-9 items-center justify-center rounded-full border border-primary bg-surface-low text-primary transition-colors duration-200 group-hover:bg-primary group-hover:text-on-primary">
            <Logo size={20} />
          </span>
          <span className="font-headline text-xl font-semibold sm:text-[1.4rem]">{t("brand")}</span>
        </Link>

        <nav aria-label={t("nav_label")} className="hidden items-center gap-8 md:flex">
          {links.map((l) => (
            <a key={l.href} href={l.href} className="link-grow text-[15px] text-ink-soft hover:text-primary">
              {l.label}
            </a>
          ))}
        </nav>

        <div className="flex items-center gap-3">
          <LanguageSwitch />
          <Link
            href="/help"
            className="hidden min-h-11 items-center rounded-full bg-primary px-5 text-[15px] font-semibold text-on-primary shadow-[0_6px_18px_-6px_rgba(150,52,38,0.4)] hover:bg-primary-hover hover:shadow-[0_10px_22px_-6px_rgba(150,52,38,0.5)] lg:inline-flex transition-all duration-200 ease-out hover:-translate-y-0.5 active:translate-y-0 active:scale-[0.98]"
          >
            {t("get_help_now")}
          </Link>
        </div>
      </div>
    </header>
  );
}
