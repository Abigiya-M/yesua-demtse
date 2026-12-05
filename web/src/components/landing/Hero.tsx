"use client";

import Image from "next/image";
import Link from "next/link";
import type { CSSProperties } from "react";
import { ArrowRight } from "lucide-react";
import { useLanguage } from "@/i18n/LanguageProvider";
import { tiltReset, tiltToward } from "@/lib/pointer";

const step = (i: number) => ({ "--i": i }) as CSSProperties;
const lift = "transition-all duration-200 ease-out hover:-translate-y-0.5 active:translate-y-0 active:scale-[0.98]";

export default function Hero() {
  const { t } = useLanguage();

  return (
    <section className="relative overflow-hidden bg-linear-to-b from-surface-low to-surface px-4 pb-14 pt-10 sm:px-6 lg:px-10 lg:pb-20 lg:pt-14">
      {/* Two soft patches of colour that drift slowly behind the content */}
      <div aria-hidden="true" className="float-slow pointer-events-none absolute -left-24 top-10 h-80 w-80 rounded-full bg-primary-soft/45 blur-3xl" />
      <div aria-hidden="true" className="float-slower pointer-events-none absolute -right-16 bottom-0 h-96 w-96 rounded-full bg-gold-light/20 blur-3xl" />

      <div className="relative mx-auto grid max-w-[88rem] grid-cols-1 items-center gap-10 lg:grid-cols-12 lg:gap-14">
        <div className="flex flex-col items-start gap-6 lg:col-span-7">
          <span style={step(0)} className="rise-in inline-flex w-fit items-center gap-2 rounded-full border border-line bg-surface-card px-3.5 py-1.5 text-[11px] font-semibold uppercase tracking-[0.11em] text-primary">
            <span aria-hidden="true" className="pulse-dot h-1.5 w-1.5 rounded-full bg-primary" />
            {t("hero_eyebrow")}
          </span>

          <h1 style={step(1)} className="rise-in font-headline text-[2.75rem] font-semibold leading-[1.05] tracking-tight text-balance text-ink sm:text-6xl lg:text-[5.25rem]">
            {t("hero_title_before")}
            <em className="relative inline-block font-medium italic text-primary">
              {t("hero_title_em")}
              <svg aria-hidden="true" viewBox="0 0 200 12" preserveAspectRatio="none" className="draw-underline absolute -bottom-[0.06em] left-0 h-[0.16em] w-full">
                <path d="M3 8C45 2 110 11 197 4" fill="none" stroke="currentColor" strokeWidth="3" strokeLinecap="round" pathLength={1} />
              </svg>
            </em>
            {t("hero_title_after")}
          </h1>

          <p style={step(2)} className="rise-in max-w-2xl text-lg text-pretty text-ink-soft lg:text-xl lg:leading-relaxed">
            {t("hero_subtitle")}
          </p>

          <div style={step(3)} className="rise-in flex w-full flex-col gap-3 pt-2 sm:w-auto sm:flex-row sm:items-center sm:gap-3.5">
            <Link
              href="/help"
              className={`inline-flex min-h-14 items-center justify-center rounded-full bg-primary px-8 text-base font-semibold text-on-primary shadow-[0_10px_24px_-8px_rgba(150,52,38,0.45)] hover:bg-primary-hover hover:shadow-[0_16px_30px_-8px_rgba(150,52,38,0.55)] ${lift}`}
            >
              {t("get_help_now")}
            </Link>
            <Link
              href="/chat"
              className={`group inline-flex min-h-14 items-center justify-center gap-2 rounded-full border border-line bg-surface-card px-8 text-base font-semibold text-ink shadow-sm hover:border-primary/50 hover:shadow-md ${lift}`}
            >
              {t("talk_to_us")}
              <ArrowRight size={18} aria-hidden="true" className="text-primary transition-transform duration-200 group-hover:translate-x-1" />
            </Link>
          </div>

          <p style={step(4)} className="rise-in pt-1 font-headline text-xl italic text-ink-soft lg:text-2xl">
            {t("hero_note")}
          </p>
        </div>

        <div style={step(2)} className="rise-in flex justify-center lg:col-span-5 lg:justify-end">
          {/* The frame leans toward the cursor */}
          <figure
            onMouseMove={tiltToward}
            onMouseLeave={tiltReset}
            className="tilt group w-full max-w-md rounded-2xl border border-line bg-surface-card p-2 shadow-[0_18px_40px_-14px_rgba(48,35,31,0.16)] hover:shadow-[0_30px_60px_-18px_rgba(48,35,31,0.3)] lg:max-w-[31rem]"
          >
            <div className="overflow-hidden rounded-xl">
              <Image
                src="/images/seated-woman.webp"
                alt={t("hero_image_alt")}
                width={896}
                height={1200}
                priority
                sizes="(min-width: 1024px) 480px, 92vw"
                className="h-auto w-full transition-transform duration-700 ease-out group-hover:scale-[1.04]"
              />
            </div>
          </figure>
        </div>
      </div>
    </section>
  );
}
