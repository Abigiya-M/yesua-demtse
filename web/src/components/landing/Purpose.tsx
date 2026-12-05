"use client";

import Image from "next/image";
import { useLanguage } from "@/i18n/LanguageProvider";

// "You are not alone": the illustration is the whole background, with the woman on the left
// looking toward the words, which sit inside a soft, hand-drawn-looking shape on the right.
export default function Purpose() {
  const { t } = useLanguage();

  return (
    <section className="group/purpose relative isolate overflow-hidden bg-[#f2e8d6] px-4 sm:px-6 lg:px-10">
      {/* Illustration. Its own background is the same cream as the section, so the two read as one picture. */}
      <div className="purpose-art pointer-events-none relative mx-auto -mb-4 h-64 w-full max-w-[15rem] md:absolute md:bottom-0 md:left-0 md:mb-0 md:h-[86%] md:max-h-[30rem] md:w-[38%] md:max-w-none lg:left-[3%] lg:w-[34%]">
        <Image
          src="/images/profile.webp"
          alt={t("purpose_image_alt")}
          fill
          sizes="(min-width: 768px) 36vw, 240px"
          className="object-contain object-bottom transition-transform duration-[2500ms] ease-out group-hover/purpose:scale-[1.03] md:object-left-bottom"
        />
      </div>

      {/* Two soft patches of colour drifting behind the words */}
      <div aria-hidden="true" className="float-slow pointer-events-none absolute right-[8%] top-6 -z-10 hidden h-64 w-64 rounded-full bg-primary-soft/50 blur-3xl lg:block" />
      <div aria-hidden="true" className="float-slower pointer-events-none absolute bottom-6 right-[30%] -z-10 hidden h-64 w-64 rounded-full bg-gold-light/25 blur-3xl lg:block" />

      <div className="relative mx-auto grid max-w-[88rem] grid-cols-1 items-center pb-14 md:min-h-[30rem] md:grid-cols-12 md:py-14 lg:min-h-[34rem] lg:py-16">
        <div className="reveal md:col-span-7 md:col-start-6">
          {/* Irregular shape: an outer dashed outline and the filled shape both change slowly */}
          <div className="blob-frame relative mx-auto max-w-2xl">
            <div className="blob flex flex-col gap-5 border-2 border-primary/55 bg-surface-card/90 px-8 py-12 shadow-[0_24px_60px_-24px_rgba(150,52,38,0.35)] backdrop-blur-sm transition-shadow duration-500 hover:shadow-[0_32px_70px_-22px_rgba(150,52,38,0.5)] sm:px-14 sm:py-14 lg:px-24 lg:py-20">
              <span className="text-[11px] font-semibold uppercase tracking-[0.14em] text-primary">{t("purpose_eyebrow")}</span>
              <h2 className="font-headline text-[1.9rem] font-semibold leading-[1.12] text-balance text-ink lg:text-[2.6rem]">
                {t("purpose_title")}
              </h2>
              <p className="text-lg text-pretty text-ink-soft">{t("purpose_text")}</p>
            </div>
          </div>
        </div>
      </div>
    </section>
  );
}
