"use client";

import Link from "next/link";
import { ArrowRight } from "lucide-react";
import { useLanguage } from "@/i18n/LanguageProvider";

export default function FinalCta() {
  const { t } = useLanguage();

  return (
    <section className="bg-ink px-4 py-16 text-surface sm:px-6 lg:px-10 lg:py-20">
      <div className="reveal mx-auto flex max-w-3xl flex-col items-center gap-5 text-center">
        <span className="text-[11px] font-semibold uppercase tracking-[0.11em] text-gold-light">{t("brand")}</span>
        <h2 className="font-headline text-[2rem] font-semibold leading-[1.12] tracking-tight text-balance lg:text-5xl">
          {t("cta_title_before")}
          <em className="font-medium italic text-gold-light">{t("cta_title_em")}</em>
          {t("cta_title_after")}
        </h2>
        <p className="text-lg text-cream">{t("cta_text")}</p>
        <div className="flex w-full flex-col items-center justify-center gap-3 pt-2 sm:w-auto sm:flex-row sm:gap-3.5">
          <Link
            href="/help"
            className="inline-flex min-h-13 w-full items-center justify-center rounded-full bg-primary px-7 font-semibold text-on-primary hover:bg-primary-hover hover:shadow-[0_14px_28px_-8px_rgba(184,71,53,0.6)] sm:w-auto transition-all duration-200 ease-out hover:-translate-y-0.5 active:translate-y-0 active:scale-[0.98]"
          >
            {t("get_help_now")}
          </Link>
          <Link
            href="/chat"
            className="group inline-flex min-h-13 w-full items-center justify-center gap-2 rounded-full border border-gold-light px-7 font-semibold text-surface hover:bg-gold-light hover:text-ink sm:w-auto transition-all duration-200 ease-out hover:-translate-y-0.5 active:translate-y-0 active:scale-[0.98]"
          >
            {t("talk_to_us")}
            <ArrowRight size={18} aria-hidden="true" className="transition-transform duration-200 group-hover:translate-x-1" />
          </Link>
        </div>
      </div>
    </section>
  );
}
