"use client";

import Image from "next/image";
import { useLanguage } from "@/i18n/LanguageProvider";

export default function Purpose() {
  const { t } = useLanguage();

  return (
    <section className="border-t border-line bg-surface px-4 py-16 sm:px-6 lg:px-10 lg:py-20">
      <div className="mx-auto grid max-w-[88rem] grid-cols-1 items-center gap-10 lg:grid-cols-12 lg:gap-16">
        <figure className="reveal group rounded-2xl lg:col-span-7 border border-line bg-surface-card p-2 shadow-[0_16px_36px_-14px_rgba(48,35,31,0.14)] transition-all duration-500 ease-out hover:-translate-y-1.5 hover:shadow-[0_26px_52px_-16px_rgba(48,35,31,0.24)]">
          <div className="overflow-hidden rounded-xl">
          <Image
            src="/images/women-together.webp"
            alt={t("purpose_image_alt")}
            width={1200}
            height={896}
            sizes="(min-width: 1024px) 56vw, 92vw"
            className="h-auto w-full transition-transform duration-700 ease-out group-hover:scale-[1.04]"
          />
          </div>
        </figure>
        <div className="reveal flex flex-col gap-5 lg:col-span-5">
          <span className="text-[11px] font-semibold uppercase tracking-[0.11em] text-primary">{t("purpose_eyebrow")}</span>
          <h2 className="font-headline text-[1.9rem] font-semibold leading-[1.14] text-balance text-ink lg:text-5xl">
            {t("purpose_title")}
          </h2>
          <p className="text-lg text-pretty text-ink-soft">{t("purpose_text")}</p>
        </div>
      </div>
    </section>
  );
}
