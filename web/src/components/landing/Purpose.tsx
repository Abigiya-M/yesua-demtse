"use client";

import Image from "next/image";
import { useLanguage } from "@/i18n/LanguageProvider";

export default function Purpose() {
  const { t } = useLanguage();

  return (
    <section className="border-t border-line bg-surface px-4 py-16 lg:px-6">
      <div className="mx-auto grid max-w-5xl grid-cols-1 items-center gap-10 lg:grid-cols-2">
        <figure className="rounded-2xl border border-line bg-surface-card p-2 shadow-[0_16px_36px_-14px_rgba(48,35,31,0.14)]">
          <Image
            src="/images/women-together.webp"
            alt={t("purpose_image_alt")}
            width={1200}
            height={896}
            sizes="(min-width: 1024px) 480px, 92vw"
            className="h-auto w-full rounded-xl"
          />
        </figure>
        <div className="flex flex-col gap-4">
          <span className="text-[11px] font-semibold uppercase tracking-[0.11em] text-primary">{t("purpose_eyebrow")}</span>
          <h2 className="font-headline text-[1.9rem] font-semibold leading-[1.16] text-balance text-ink lg:text-4xl">
            {t("purpose_title")}
          </h2>
          <p className="text-pretty text-ink-soft">{t("purpose_text")}</p>
        </div>
      </div>
    </section>
  );
}
