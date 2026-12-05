"use client";

import Image from "next/image";
import Link from "next/link";
import { ArrowRight } from "lucide-react";
import { useLanguage } from "@/i18n/LanguageProvider";

export default function Hero() {
  const { t } = useLanguage();

  return (
    <section className="bg-linear-to-b from-surface-low to-surface px-4 pb-14 pt-10 lg:px-6 lg:pb-20 lg:pt-12">
      <div className="mx-auto grid max-w-6xl grid-cols-1 items-center gap-10 lg:grid-cols-12">
        <div className="flex flex-col items-start gap-5 lg:col-span-7">
          <span className="inline-flex w-fit items-center rounded-full border border-line bg-surface-card px-3.5 py-1.5 text-[11px] font-semibold uppercase tracking-[0.11em] text-primary">
            {t("hero_eyebrow")}
          </span>

          <h1 className="font-headline text-[2.6rem] font-semibold leading-[1.06] tracking-tight text-balance text-ink lg:text-[4rem]">
            {t("hero_title_before")}
            <em className="font-medium italic text-primary">{t("hero_title_em")}</em>
            {t("hero_title_after")}
          </h1>

          <p className="max-w-prose text-lg text-pretty text-ink-soft">{t("hero_subtitle")}</p>

          <div className="flex w-full flex-col gap-3 pt-2 sm:w-auto sm:flex-row sm:items-center sm:gap-3.5">
            <Link
              href="/help"
              className="inline-flex min-h-14 items-center justify-center rounded-full bg-primary px-7 text-base font-semibold text-on-primary shadow-[0_10px_24px_-8px_rgba(150,52,38,0.45)] transition-colors hover:bg-primary-hover"
            >
              {t("get_help_now")}
            </Link>
            <Link
              href="/chat"
              className="inline-flex min-h-14 items-center justify-center gap-2 rounded-full border border-line bg-surface-card px-7 text-base font-semibold text-ink shadow-sm transition-colors hover:bg-surface-low"
            >
              {t("talk_to_us")}
              <ArrowRight size={18} aria-hidden="true" className="text-primary" />
            </Link>
          </div>

          <p className="pt-1 font-headline text-xl italic text-ink-soft">{t("hero_note")}</p>
        </div>

        <div className="flex justify-center lg:col-span-5 lg:justify-end">
          <figure className="w-full max-w-sm rounded-2xl border border-line bg-surface-card p-2 shadow-[0_18px_40px_-14px_rgba(48,35,31,0.16)]">
            <Image
              src="/images/seated-woman.webp"
              alt={t("hero_image_alt")}
              width={896}
              height={1200}
              priority
              sizes="(min-width: 1024px) 368px, 90vw"
              className="h-auto w-full rounded-xl"
            />
          </figure>
        </div>
      </div>
    </section>
  );
}
