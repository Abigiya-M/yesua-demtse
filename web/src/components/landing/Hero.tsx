"use client";

import Image from "next/image";
import Link from "next/link";
import { ArrowRight } from "lucide-react";
import { useLanguage } from "@/i18n/LanguageProvider";

export default function Hero() {
  const { t } = useLanguage();

  return (
    <section className="relative overflow-hidden bg-hero pt-16">
      {/* Soft ivory wash behind the text so it stays easy to read */}
      <div
        aria-hidden="true"
        className="pointer-events-none absolute inset-y-0 left-0 hidden w-2/3 bg-linear-to-r from-surface via-surface/85 to-transparent lg:block"
      />

      <div className="relative z-10 mx-auto w-full max-w-7xl px-4 pb-4 pt-12 lg:px-10 lg:py-28">
        <div className="flex max-w-xl flex-col items-start gap-6">
          <span className="text-xs font-semibold uppercase tracking-[0.12em] text-primary">
            {t("hero_eyebrow")}
          </span>

          <h1 className="font-headline text-[2.5rem] font-semibold leading-[1.1] text-balance text-ink lg:text-[4rem]">
            {t("hero_title_before")}
            <em className="font-medium italic text-primary">{t("hero_title_em")}</em>
            {t("hero_title_after")}
          </h1>

          <p className="max-w-prose text-lg text-pretty text-ink-soft">{t("hero_subtitle")}</p>

          <div className="flex w-full flex-col gap-3 pt-2 sm:w-auto sm:flex-row sm:items-center sm:gap-4">
            <Link
              href="/help"
              className="inline-flex min-h-14 items-center justify-center rounded bg-primary px-7 text-base font-semibold text-on-primary shadow-[0_8px_20px_-6px_rgba(150,52,38,0.4)] transition-colors hover:bg-primary-hover"
            >
              {t("get_help_now")}
            </Link>
            <Link
              href="/chat"
              className="inline-flex min-h-14 items-center justify-center gap-2 rounded border border-outline bg-surface-card px-7 text-base font-semibold text-ink transition-colors hover:border-primary hover:text-primary"
            >
              {t("talk_to_us")}
              <ArrowRight size={18} aria-hidden="true" />
            </Link>
          </div>

          <p className="w-full border-t border-line pt-4 text-[15px] text-ink-soft">{t("hero_note")}</p>
        </div>
      </div>

      <div className="hero-art relative mx-auto h-72 w-full max-w-sm lg:absolute lg:inset-y-0 lg:right-0 lg:h-auto lg:w-1/2 lg:max-w-none">
        <Image
          src="/images/hero.webp"
          alt={t("hero_image_alt")}
          fill
          priority
          sizes="(min-width: 1024px) 50vw, 384px"
          className="object-contain object-bottom"
        />
      </div>
    </section>
  );
}
