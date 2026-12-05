"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { useLanguage } from "@/i18n/LanguageProvider";
import LanguageSwitch from "@/components/LanguageSwitch";
import Logo from "./Logo";

const SECTIONS = ["help", "safety"] as const;

export default function SiteHeader() {
  const { t } = useLanguage();
  const [active, setActive] = useState<string | null>(null);

  // Highlight the menu link of the section that is on screen.
  useEffect(() => {
    const seen = new Map<string, boolean>();
    const observer = new IntersectionObserver(
      (entries) => {
        entries.forEach((e) => seen.set(e.target.id, e.isIntersecting));
        setActive(SECTIONS.find((id) => seen.get(id)) ?? null);
      },
      { rootMargin: "-45% 0px -45% 0px" },
    );
    SECTIONS.forEach((id) => {
      const el = document.getElementById(id);
      if (el) observer.observe(el);
    });
    return () => observer.disconnect();
  }, []);

  const links = [
    { id: "help", label: t("nav_help") },
    { id: "safety", label: t("nav_safety") },
  ];

  return (
    <header className="border-b border-line bg-surface-card/95 backdrop-blur-md lg:sticky lg:top-12 lg:z-30">
      <div className="mx-auto flex max-w-[88rem] items-center justify-between gap-4 px-4 py-3.5 sm:px-6 lg:px-10">
        <Link href="/" className="group flex items-center gap-2.5 text-ink">
          <span className="flex h-9 w-9 items-center justify-center rounded-full border border-primary bg-surface-low text-primary transition-all duration-300 group-hover:rotate-[-8deg] group-hover:bg-primary group-hover:text-on-primary">
            <Logo size={20} />
          </span>
          <span className="font-headline text-xl font-semibold sm:text-[1.4rem]">{t("brand")}</span>
        </Link>

        <nav aria-label={t("nav_label")} className="hidden items-center gap-2 md:flex">
          {links.map((l) => (
            <a
              key={l.id}
              href={`#${l.id}`}
              aria-current={active === l.id ? "true" : undefined}
              className={`rounded-full px-4 py-2 text-[15px] transition-colors duration-200 ${
                active === l.id ? "bg-primary-soft/60 font-semibold text-primary" : "text-ink-soft hover:bg-surface-low hover:text-primary"
              }`}
            >
              {l.label}
            </a>
          ))}
        </nav>

        <div className="flex items-center gap-3">
          <LanguageSwitch />
          <Link
            href="/help"
            className="hidden min-h-11 items-center rounded-full bg-primary px-5 text-[15px] font-semibold text-on-primary shadow-[0_6px_18px_-6px_rgba(150,52,38,0.4)] transition-all duration-200 ease-out hover:-translate-y-0.5 hover:bg-primary-hover hover:shadow-[0_10px_22px_-6px_rgba(150,52,38,0.5)] active:translate-y-0 active:scale-[0.98] lg:inline-flex"
          >
            {t("get_help_now")}
          </Link>
        </div>
      </div>
    </header>
  );
}
