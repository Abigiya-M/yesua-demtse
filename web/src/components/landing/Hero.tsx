"use client";

import Image from "next/image";
import Link from "next/link";
import type { CSSProperties } from "react";
import { ArrowRight } from "lucide-react";
import { useLanguage } from "@/i18n/LanguageProvider";

const step = (i: number) => ({ "--i": i }) as CSSProperties;
const lift = "transition-all duration-200 ease-out hover:-translate-y-0.5 active:translate-y-0 active:scale-[0.98]";

// Full-width hero: the illustration fills the right side, a warm wash on the left carries the text,
// and a soft wave closes the bottom edge.
export default function Hero() {
  const { t } = useLanguage();

  return (
    <section className="relative isolate overflow-hidden bg-[#7a2a1e] text-on-primary">
      {/* Picture: bottom half on phones, right side on wide screens */}
      <div className="hero-zoom absolute inset-x-0 bottom-0 -z-20 h-[40%] lg:inset-y-0 lg:left-auto lg:right-0 lg:h-full lg:w-[64%]">
        <Image
          src="/images/women-together.webp"
          alt={t("hero_image_alt")}
          fill
          priority
          sizes="(min-width: 1024px) 64vw, 100vw"
          className="object-cover object-[70%_30%]"
        />
      </div>

      {/* Warm wash so the text is always easy to read: top-down on phones, left-to-right on wide screens */}
      <div aria-hidden="true" className="absolute inset-0 -z-10 bg-linear-to-b from-[#7a2a1e] from-60% via-[#7a2a1e]/80 via-72% to-transparent to-95% lg:hidden" />
      <div aria-hidden="true" className="absolute inset-0 -z-10 hidden bg-linear-to-r from-[#7a2a1e] from-44% via-[#7a2a1e]/75 via-56% to-transparent to-76% lg:block" />
      {/* A soft glow like a low sun */}
      <div aria-hidden="true" className="float-slow pointer-events-none absolute -left-20 -top-10 -z-10 h-96 w-96 rounded-full bg-gold-light/25 blur-3xl" />

      <div className="mx-auto max-w-[88rem] px-4 pb-[21rem] pt-28 sm:px-6 lg:px-10 lg:pb-44 lg:pt-40">
        <div className="flex max-w-xl flex-col items-start gap-6">
          <span style={step(0)} className="rise-in inline-flex items-center gap-2.5 text-xs font-semibold uppercase tracking-[0.16em] text-gold-light">
            <span aria-hidden="true" className="pulse-dot h-1.5 w-1.5 rounded-full bg-gold-light" />
            {t("hero_eyebrow")}
          </span>

          <h1 style={step(1)} className="rise-in font-headline text-[2.9rem] font-semibold leading-[1.04] tracking-tight text-balance sm:text-6xl lg:text-[5.25rem]">
            {t("hero_title_before")}
            <em className="relative inline-block font-medium italic text-[#f3d9a4]">
              {t("hero_title_em")}
              <svg aria-hidden="true" viewBox="0 0 200 12" preserveAspectRatio="none" className="draw-underline absolute -bottom-[0.06em] left-0 h-[0.16em] w-full">
                <path d="M3 8C45 2 110 11 197 4" fill="none" stroke="currentColor" strokeWidth="3" strokeLinecap="round" pathLength={1} />
              </svg>
            </em>
            {t("hero_title_after")}
          </h1>

          <p style={step(2)} className="rise-in max-w-lg text-lg text-pretty text-cream lg:text-xl lg:leading-relaxed">
            {t("hero_subtitle")}
          </p>

          <div style={step(3)} className="rise-in flex w-full flex-col gap-3 pt-2 sm:w-auto sm:flex-row sm:items-center sm:gap-3.5">
            <Link
              href="/help"
              className={`inline-flex min-h-14 items-center justify-center rounded-full bg-on-primary px-8 text-base font-semibold text-primary shadow-[0_14px_30px_-10px_rgba(34,34,38,0.3)] hover:bg-cream hover:shadow-[0_18px_36px_-10px_rgba(34,34,38,0.3)] ${lift}`}
            >
              {t("get_help_now")}
            </Link>
            <Link
              href="/chat"
              className={`group inline-flex min-h-14 items-center justify-center gap-2 rounded-full border border-on-primary/70 px-8 text-base font-semibold text-on-primary hover:bg-on-primary/15 ${lift}`}
            >
              {t("talk_to_us")}
              <ArrowRight size={20} aria-hidden="true" className="transition-transform duration-200 group-hover:translate-x-1" />
            </Link>
          </div>

          <p style={step(4)} className="rise-in pt-1 font-headline text-xl italic text-cream lg:text-2xl">
            {t("hero_note")}
          </p>
        </div>
      </div>

      {/* Wave edge in the colour of the next section */}
      <svg aria-hidden="true" viewBox="0 0 1440 90" preserveAspectRatio="none" className="absolute inset-x-0 -bottom-px block h-12 w-full text-surface-card lg:h-20">
        <path fill="currentColor" d="M0 54C150 92 330 18 520 38s330 62 520 34 270-58 400-30v48H0Z" />
      </svg>
    </section>
  );
}
