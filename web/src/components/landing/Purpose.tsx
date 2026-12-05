"use client";

import Image from "next/image";
import { useLanguage } from "@/i18n/LanguageProvider";
import SectionHeading from "./SectionHeading";

export default function Purpose() {
  const { t } = useLanguage();

  return (
    <section className="border-y border-line bg-surface-low py-16 lg:py-24">
      <div className="mx-auto grid max-w-7xl grid-cols-1 items-center gap-10 px-4 lg:grid-cols-12 lg:gap-14 lg:px-10">
        <figure className="relative aspect-[3/2] overflow-hidden rounded-lg border border-line bg-cream shadow-[0_18px_40px_-12px_rgba(48,35,31,0.18)] lg:col-span-7">
          <Image
            src="/images/coffee-ceremony.webp"
            alt={t("purpose_image_alt")}
            fill
            sizes="(min-width: 1024px) 58vw, 100vw"
            className="object-cover"
          />
        </figure>
        <div className="flex flex-col gap-6 lg:col-span-5">
          <SectionHeading eyebrow={t("purpose_eyebrow")} title={t("purpose_title")} tone="gold" />
          <p className="max-w-prose text-lg text-pretty text-ink-soft">{t("purpose_text")}</p>
        </div>
      </div>
    </section>
  );
}
