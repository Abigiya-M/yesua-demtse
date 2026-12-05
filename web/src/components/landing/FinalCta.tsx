"use client";

import Link from "next/link";
import { ArrowRight, Heart } from "lucide-react";
import { useLanguage } from "@/i18n/LanguageProvider";

const lift = "transition-all duration-200 ease-out hover:-translate-y-0.5 active:translate-y-0 active:scale-[0.98]";

// Closing band: a handwritten line, the last invitation, and a sunrise scene.
// The scene is drawn here in SVG. To use an illustration instead, replace <Sunrise /> with an image.
export default function FinalCta() {
  const { t } = useLanguage();

  return (
    <section className="relative isolate overflow-hidden bg-linear-to-r from-[#8a2f22] via-[#b4533a] to-[#dd9a5f] px-4 pb-16 pt-24 text-on-primary sm:px-6 lg:px-10 lg:pb-20 lg:pt-32">
      {/* Wave edge in the colour of the section above */}
      <svg aria-hidden="true" viewBox="0 0 1440 90" preserveAspectRatio="none" className="absolute inset-x-0 -top-px block h-12 w-full rotate-180 text-surface-card lg:h-20">
        <path fill="currentColor" d="M0 54C150 92 330 18 520 38s330 62 520 34 270-58 400-30v48H0Z" />
      </svg>

      <Sunrise />

      <div className="reveal mx-auto grid max-w-[88rem] grid-cols-1 items-center gap-10 lg:grid-cols-12 lg:gap-12">
        <div className="flex gap-4 lg:col-span-4">
          <span aria-hidden="true" className="font-headline text-7xl leading-none text-[#f3d9a4]/80">“</span>
          <p className="font-script text-[2.4rem] leading-[1.15] text-on-primary lg:text-5xl">
            {t("cta_quote_1")}
            <br />
            {t("cta_quote_2")}
            <Heart size={22} aria-hidden="true" className="ml-2 inline-block text-[#f3d9a4]" />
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
              className={`inline-flex min-h-13 items-center justify-center rounded-full bg-on-primary px-7 font-semibold text-primary shadow-[0_14px_30px_-10px_rgba(0,0,0,0.45)] hover:bg-cream ${lift}`}
            >
              {t("get_help_now")}
            </Link>
            <Link
              href="/chat"
              className={`group inline-flex min-h-13 items-center justify-center gap-2 rounded-full border border-on-primary/70 px-7 font-semibold text-on-primary hover:bg-white/15 ${lift}`}
            >
              {t("talk_to_us")}
              <ArrowRight size={18} aria-hidden="true" className="transition-transform duration-200 group-hover:translate-x-1" />
            </Link>
          </div>
        </div>
      </div>
    </section>
  );
}

// A calm sunrise over hills with a few birds. Decorative only.
function Sunrise() {
  return (
    <svg
      aria-hidden="true"
      viewBox="0 0 720 360"
      preserveAspectRatio="xMaxYMax slice"
      className="pointer-events-none absolute inset-0 -z-10 h-full w-full opacity-60 lg:opacity-100"
    >
      <circle className="sun-rise" cx="585" cy="176" r="74" fill="#fbe7b9" />
      <circle className="sun-rise" cx="585" cy="176" r="104" fill="#fbe7b9" opacity="0.22" />
      <g className="glide" fill="none" stroke="#5a1f17" strokeWidth="2.2" strokeLinecap="round">
        <path d="M352 96q8-9 15 0q7-9 15 0" />
        <path d="M410 66q6-7 11 0q6-7 11 0" />
        <path d="M612 84q7-8 13 0q7-8 13 0" />
      </g>
      <path d="M0 290C120 232 240 262 350 236s200-74 370-34v158H0Z" fill="#9c3b2a" opacity="0.55" />
      <path d="M0 322C140 270 260 312 400 280s210-60 320-26v106H0Z" fill="#7a2a1e" opacity="0.8" />
      <path d="M0 346C170 312 330 344 470 322s170-30 250-14v52H0Z" fill="#5a1f17" />
      {/* Grasses in the foreground */}
      <g fill="none" stroke="#3d1510" strokeWidth="3" strokeLinecap="round">
        <path d="M560 344q4-34-12-58M572 344q2-40 14-66M586 344q8-26 26-40" />
        <path d="M120 350q2-24-10-40M132 350q4-28 16-44" />
      </g>
    </svg>
  );
}
