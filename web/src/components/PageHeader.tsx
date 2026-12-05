"use client";

import Link from "next/link";
import { useLanguage } from "@/i18n/LanguageProvider";
import LanguageSwitch from "./LanguageSwitch";
import Logo from "./landing/Logo";

// Simple header for the inner survivor pages: logo and language switch.
export default function PageHeader() {
  const { t } = useLanguage();

  return (
    <header className="border-b border-line bg-surface">
      <div className="mx-auto flex h-16 max-w-xl items-center justify-between gap-3 px-4">
        <Link href="/" className="flex items-center gap-2.5 text-ink">
          <Logo size={24} className="text-primary" />
          <span className="font-headline text-xl font-semibold tracking-wide sm:text-2xl">{t("brand")}</span>
        </Link>
        <LanguageSwitch />
      </div>
    </header>
  );
}
