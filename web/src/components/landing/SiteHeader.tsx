"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { useLanguage } from "@/i18n/LanguageProvider";
import LanguageSwitch from "@/components/LanguageSwitch";
import Logo from "./Logo";

const SECTIONS = ["help", "safety"] as const;

// Sits on top of the hero picture: see-through at the top of the page, solid once you scroll.
export default function SiteHeader() {
  const { t } = useLanguage();
  const [active, setActive] = useState<string | null>(null);
  const [solid, setSolid] = useState(false);

  useEffect(() => {
    const onScroll = () => setSolid(window.scrollY > 40);
    onScroll();
    window.addEventListener("scroll", onScroll, { passive: true });
    return () => window.removeEventListener("scroll", onScroll);
  }, []);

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

  const linkStyle = (isActive: boolean) => {
    if (solid) return isActive ? "bg-primary-soft/60 font-semibold text-primary" : "text-ink-soft hover:bg-surface-low hover:text-primary";
    return isActive ? "bg-on-primary/20 font-semibold text-on-primary" : "text-on-primary/90 hover:bg-on-primary/15 hover:text-on-primary";
  };

  return (
    <header
      className={`absolute inset-x-0 top-12 z-30 transition-[background-color,border-color,box-shadow] duration-300 lg:fixed ${
        solid ? "border-b border-line bg-surface-card/95 shadow-sm backdrop-blur-md" : "border-b border-transparent"
      }`}
    >
      <div className="mx-auto flex max-w-[88rem] items-center justify-between gap-4 px-4 py-3.5 sm:px-6 lg:px-10">
        <Link href="/" className={`group flex items-center gap-2.5 transition-colors duration-300 ${solid ? "text-ink" : "text-on-primary"}`}>
          <span
            className={`flex h-9 w-9 items-center justify-center rounded-full border transition-all duration-300 group-hover:rotate-[-8deg] ${
              solid
                ? "border-primary bg-surface-low text-primary group-hover:bg-primary group-hover:text-on-primary"
                : "border-on-primary/70 bg-on-primary/10 text-on-primary group-hover:bg-on-primary group-hover:text-primary"
            }`}
          >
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
              className={`rounded-full px-4 py-2 text-[15px] transition-colors duration-200 ${linkStyle(active === l.id)}`}
            >
              {l.label}
            </a>
          ))}
        </nav>

        <div className="flex items-center gap-3">
          <LanguageSwitch />
          <Link
            href="/help"
            className={`hidden min-h-11 items-center rounded-full px-5 text-[15px] font-semibold transition-all duration-200 ease-out hover:-translate-y-0.5 active:translate-y-0 active:scale-[0.98] lg:inline-flex ${
              solid
                ? "bg-primary text-on-primary shadow-[0_6px_18px_-6px_rgba(34,34,38,0.22)] hover:bg-primary-hover"
                : "bg-on-primary text-primary shadow-[0_8px_20px_-8px_rgba(34,34,38,0.27)] hover:bg-cream"
            }`}
          >
            {t("get_help_now")}
          </Link>
        </div>
      </div>
    </header>
  );
}
