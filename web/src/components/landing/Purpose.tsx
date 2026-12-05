"use client";

import Image from "next/image";
import { useLanguage } from "@/i18n/LanguageProvider";
import SectionHeading from "./SectionHeading";

export default function Purpose() {
  const { t } = useLanguage();

  return (
    <section className="border-y border-line bg-surface-low py-16 lg:py-24">
      <div className="mx-auto grid max-w-7xl grid-cols-1 items-center gap-10 px-4 lg:grid-cols-2 lg:gap-12 lg:px-10">
        <div className="flex flex-col gap-6">
          <SectionHeading eyebrow={t("purpose_eyebrow")} title={t("purpose_title")} tone="gold" />
          <p className="max-w-prose text-lg text-pretty text-ink-soft">{t("purpose_text")}</p>
        </div>
        <figure className="relative h-72 overflow-hidden rounded-lg border border-line bg-cream shadow-[0_12px_32px_-8px_rgba(48,35,31,0.12)] lg:h-96">
          <Image
            src="/images/together.webp"
            alt={t("purpose_image_alt")}
            fill
            sizes="(min-width: 1024px) 50vw, 100vw"
            className="object-cover"
          />
        </figure>
      </div>
    </section>
  );
}
