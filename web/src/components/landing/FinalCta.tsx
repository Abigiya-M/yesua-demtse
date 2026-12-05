"use client";

import Link from "next/link";
import { ArrowRight } from "lucide-react";
import { useLanguage } from "@/i18n/LanguageProvider";

export default function FinalCta() {
  const { t } = useLanguage();

  return (
    <section className="bg-ink py-16 text-surface lg:py-24">
      <div className="mx-auto flex max-w-4xl flex-col items-center gap-6 px-4 text-center lg:px-10">
        <span className="text-xs font-semibold uppercase tracking-[0.12em] text-gold-light">{t("brand")}</span>
        <h2 className="font-headline text-[2rem] font-semibold leading-[1.15] text-balance lg:text-5xl">
          {t("cta_title_before")}
          <em className="font-medium italic text-rose">{t("cta_title_em")}</em>
          {t("cta_title_after")}
        </h2>
        <p className="max-w-xl text-lg text-pretty text-cream">{t("cta_text")}</p>
        <div className="flex w-full flex-col gap-3 pt-2 sm:w-auto sm:flex-row sm:gap-4">
          <Link
            href="/help"
            className="inline-flex min-h-14 items-center justify-center rounded bg-primary px-7 text-base font-semibold text-on-primary transition-colors hover:bg-primary-hover"
          >
            {t("get_help_now")}
          </Link>
          <Link
            href="/chat"
            className="inline-flex min-h-14 items-center justify-center gap-2 rounded border border-cream px-7 text-base font-semibold text-surface transition-colors hover:bg-surface hover:text-ink"
          >
            {t("talk_to_us")}
            <ArrowRight size={18} aria-hidden="true" />
          </Link>
        </div>
      </div>
    </section>
  );
}
