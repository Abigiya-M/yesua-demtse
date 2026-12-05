"use client";

import Image from "next/image";
import Link from "next/link";
import { ArrowRight, Heart } from "lucide-react";
import { useLanguage } from "@/i18n/LanguageProvider";

const lift = "transition-all duration-200 ease-out hover:-translate-y-0.5 active:translate-y-0 active:scale-[0.98]";

// Closing band: a handwritten line and the last invitation, over the sunrise illustration.
export default function FinalCta() {
  const { t } = useLanguage();

  return (
    <section className="group/band relative isolate overflow-hidden bg-[#8a2f22] px-4 pb-[19rem] pt-24 text-on-primary sm:px-6 lg:px-10 lg:pb-24 lg:pt-36">
      {/* Picture: bottom part on phones, the whole band on wide screens. It drifts slightly while the band is hovered. */}
      <div className="absolute inset-x-0 bottom-0 -z-20 h-[19rem] lg:inset-0 lg:h-full">
        <Image
          src="/images/sunrise.webp"
          alt={t("cta_image_alt")}
          fill
          sizes="100vw"
          className="object-cover object-[88%_60%] transition-transform duration-[2500ms] ease-out group-hover/band:scale-[1.03] lg:object-[100%_62%]"
        />
      </div>

      {/* Warm wash so the words are easy to read: top-down on phones, left-to-right on wide screens */}
      <div aria-hidden="true" className="absolute inset-0 -z-10 bg-linear-to-b from-[#8a2f22] from-52% via-[#8a2f22]/75 via-66% to-transparent to-88% lg:hidden" />
      <div aria-hidden="true" className="absolute inset-0 -z-10 hidden bg-linear-to-r from-[#8a2f22] from-46% via-[#8a2f22]/85 via-60% to-transparent to-76% lg:block" />

      {/* Wave edge in the colour of the section above */}
      <svg aria-hidden="true" viewBox="0 0 1440 90" preserveAspectRatio="none" className="absolute inset-x-0 -top-px block h-12 w-full rotate-180 text-surface-card lg:h-20">
        <path fill="currentColor" d="M0 54C150 92 330 18 520 38s330 62 520 34 270-58 400-30v48H0Z" />
      </svg>

      <div className="reveal mx-auto grid max-w-[88rem] grid-cols-1 items-center gap-10 lg:grid-cols-12 lg:gap-10">
        <div className="flex gap-4 lg:col-span-4">
          <span aria-hidden="true" className="font-headline text-7xl leading-none text-[#f3d9a4]/80">“</span>
          <p className="font-headline text-[2.1rem] font-medium italic leading-[1.15] lg:text-[2.75rem]">
            {t("cta_quote_1")}
            <br />
            {t("cta_quote_2")}
            <Heart size={20} aria-hidden="true" className="ml-2 inline-block text-[#f3d9a4]" />
          </p>
        </div>

        <div className="flex flex-col items-start gap-4 lg:col-span-4">
          <span className="text-[11px] font-semibold uppercase tracking-[0.14em] text-[#f3d9a4]">{t("brand")}</span>
          <h2 className="font-headline text-[1.9rem] font-semibold leading-[1.14] text-balance lg:text-4xl">
            {t("cta_title_before")}
            <em className="font-medium italic text-[#f3d9a4]">{t("cta_title_em")}</em>
            {t("cta_title_after")}
          </h2>
          <p className="text-lg text-cream">{t("cta_text")}</p>
          <div className="flex w-full flex-col gap-3 pt-2 sm:w-auto sm:flex-row sm:gap-3.5">
            <Link
              href="/help"
              className={`inline-flex min-h-13 items-center justify-center rounded-full bg-on-primary px-7 font-semibold text-primary shadow-[0_14px_30px_-10px_rgba(34,34,38,0.27)] hover:bg-cream ${lift}`}
            >
              {t("get_help_now")}
            </Link>
            <Link
              href="/chat"
              className={`group inline-flex min-h-13 items-center justify-center gap-2 rounded-full border border-on-primary/70 px-7 font-semibold text-on-primary hover:bg-on-primary/15 ${lift}`}
            >
              {t("talk_to_us")}
              <ArrowRight size={20} aria-hidden="true" className="transition-transform duration-200 group-hover:translate-x-1" />
            </Link>
          </div>
        </div>
      </div>
    </section>
  );
}
