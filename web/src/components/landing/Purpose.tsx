"use client";

import Image from "next/image";
import { useLanguage } from "@/i18n/LanguageProvider";
import { tiltReset, tiltToward } from "@/lib/pointer";

export default function Purpose() {
  const { t } = useLanguage();

  return (
    <section className="border-t border-line bg-surface px-4 py-16 sm:px-6 lg:px-10 lg:py-20">
      <div className="mx-auto grid max-w-[88rem] grid-cols-1 items-center gap-10 lg:grid-cols-12 lg:gap-16">
        <div className="reveal flex justify-center lg:col-span-5">
          {/* The frame leans toward the cursor */}
          <figure
            onMouseMove={tiltToward}
            onMouseLeave={tiltReset}
            className="tilt group w-full max-w-md rounded-2xl border border-line bg-surface-card p-2 shadow-[0_16px_36px_-14px_rgba(48,35,31,0.14)] hover:shadow-[0_30px_60px_-18px_rgba(48,35,31,0.3)]"
          >
            <div className="overflow-hidden rounded-xl">
              <Image
                src="/images/seated-woman.webp"
                alt={t("purpose_image_alt")}
                width={896}
                height={1200}
                sizes="(min-width: 1024px) 440px, 92vw"
                className="h-auto w-full transition-transform duration-700 ease-out group-hover:scale-[1.04]"
              />
            </div>
          </figure>
        </div>
        <div className="reveal flex flex-col gap-5 lg:col-span-7">
          <span className="text-[11px] font-semibold uppercase tracking-[0.11em] text-primary">{t("purpose_eyebrow")}</span>
          <h2 className="font-headline text-[2rem] font-semibold leading-[1.12] text-balance text-ink lg:text-[3.5rem]">
            {t("purpose_title")}
          </h2>
          <p className="max-w-2xl text-lg text-pretty text-ink-soft lg:text-xl lg:leading-relaxed">{t("purpose_text")}</p>
        </div>
      </div>
    </section>
  );
}
