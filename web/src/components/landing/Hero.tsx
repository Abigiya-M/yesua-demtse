"use client";

import Image from "next/image";
import Link from "next/link";
import { ArrowRight } from "lucide-react";
import { useLanguage } from "@/i18n/LanguageProvider";

export default function Hero() {
  const { t } = useLanguage();

  return (
    <section className="overflow-hidden bg-hero pt-28">
      {/* Same container as the header, so the text and the image line up with it */}
      <div className="mx-auto grid w-full max-w-7xl grid-cols-1 gap-8 px-4 lg:grid-cols-12 lg:px-10">
        <div className="flex max-w-xl flex-col items-start gap-6 pt-10 lg:col-span-7 lg:self-center lg:py-20">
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

        <div className="hero-art relative mx-auto aspect-[1145/1374] w-64 lg:col-span-5 lg:mx-0 lg:w-full lg:self-end">
          <Image
            src="/images/Ethiopian Elegance in Quiet Profile.png"
            alt={t("hero_image_alt")}
            fill
            priority
            sizes="(min-width: 1280px) 480px, (min-width: 1024px) 40vw, 256px"
            className="object-contain object-bottom"
          />
        </div>
      </div>
    </section>
  );
}
