"use client";

import Image from "next/image";
import Link from "next/link";
import { ArrowRight } from "lucide-react";
import { useLanguage } from "@/i18n/LanguageProvider";
import TiletBorder from "./TiletBorder";

export default function Hero() {
  const { t } = useLanguage();

  return (
    <section className="overflow-hidden bg-hero pt-16">
      {/* Same container as the header, so the text and the portrait line up with it */}
      <div className="mx-auto grid w-full max-w-7xl grid-cols-1 gap-x-8 px-4 lg:grid-cols-12 lg:px-10">
        <div className="flex max-w-xl flex-col items-start gap-7 pb-10 pt-12 lg:col-span-7 lg:self-center lg:py-28">
          <span className="text-xs font-semibold uppercase tracking-[0.16em] text-primary">
            {t("hero_eyebrow")}
          </span>

          <h1 className="font-headline text-[2.75rem] font-semibold leading-[1.05] text-balance text-ink lg:text-[4.75rem]">
            {t("hero_title_before")}
            <em className="font-medium italic text-primary">{t("hero_title_em")}</em>
            {t("hero_title_after")}
          </h1>

          <p className="max-w-lg text-lg text-pretty text-ink-soft lg:text-xl lg:leading-relaxed">
            {t("hero_subtitle")}
          </p>

          <div className="flex w-full flex-col gap-3 pt-1 sm:w-auto sm:flex-row sm:items-center sm:gap-4">
            <Link
              href="/help"
              className="inline-flex min-h-14 items-center justify-center rounded bg-primary px-8 text-base font-semibold text-on-primary shadow-[0_10px_24px_-8px_rgba(150,52,38,0.45)] transition-colors hover:bg-primary-hover"
            >
              {t("get_help_now")}
            </Link>
            <Link
              href="/chat"
              className="inline-flex min-h-14 items-center justify-center gap-2 rounded border border-outline bg-surface-card/70 px-8 text-base font-semibold text-ink transition-colors hover:border-primary hover:text-primary"
            >
              {t("talk_to_us")}
              <ArrowRight size={18} aria-hidden="true" />
            </Link>
          </div>

          <p className="font-headline text-xl italic text-ink-soft">{t("hero_note")}</p>
        </div>

        {/* The portrait stands on the bottom edge of the hero */}
        <div className="hero-art relative mx-auto aspect-[800/1192] w-72 lg:col-span-5 lg:mx-0 lg:w-full lg:max-w-[30rem] lg:justify-self-end lg:self-end">
          <Image
            src="/images/portrait.webp"
            alt={t("hero_image_alt")}
            fill
            priority
            sizes="(min-width: 1024px) 480px, 288px"
            className="object-contain object-bottom"
          />
        </div>
      </div>
      <TiletBorder />
    </section>
  );
}
