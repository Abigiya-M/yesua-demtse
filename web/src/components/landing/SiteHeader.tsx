"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { useLanguage } from "@/i18n/LanguageProvider";
import LanguageSwitch from "@/components/LanguageSwitch";
import Logo from "./Logo";

export default function SiteHeader() {
  const { t } = useLanguage();
  const [scrolled, setScrolled] = useState(false);

  useEffect(() => {
    const onScroll = () => setScrolled(window.scrollY > 24);
    onScroll();
    window.addEventListener("scroll", onScroll, { passive: true });
    return () => window.removeEventListener("scroll", onScroll);
  }, []);

  const links = [
    { href: "#help", label: t("nav_help") },
    { href: "#safety", label: t("nav_safety") },
    { href: "#how", label: t("nav_how") },
  ];

  return (
    <header
      className={`fixed inset-x-0 top-12 z-40 transition-colors duration-300 ${
        scrolled ? "border-b border-line bg-surface shadow-sm" : "bg-transparent"
      }`}
    >
      <div className="mx-auto flex h-16 max-w-7xl items-center justify-between gap-4 px-4 lg:px-10">
        <Link href="/" className="flex items-center gap-3 text-ink">
          <Logo className="text-primary" />
          <span className="font-headline text-2xl font-semibold tracking-wide">{t("brand")}</span>
        </Link>

        <nav aria-label={t("nav_label")} className="hidden items-center gap-8 lg:flex">
          {links.map((l) => (
            <a
              key={l.href}
              href={l.href}
              className="text-[15px] font-medium text-ink transition-colors hover:text-primary"
            >
              {l.label}
            </a>
          ))}
        </nav>

        <div className="flex items-center gap-3">
          <LanguageSwitch />
          <Link
            href="/help"
            className="hidden min-h-11 items-center rounded bg-primary px-5 text-[15px] font-semibold text-on-primary transition-colors hover:bg-primary-hover md:inline-flex"
          >
            {t("get_help_now")}
          </Link>
        </div>
      </div>
    </header>
  );
}
