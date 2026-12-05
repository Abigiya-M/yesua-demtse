"use client";

import Image from "next/image";
import { Heart } from "lucide-react";
import { useLanguage } from "@/i18n/LanguageProvider";

// "You are not alone": the woman on the left looks toward the words, which sit in a small
// hand-drawn-looking shape beside her, like something she is saying.
export default function Purpose() {
  const { t } = useLanguage();

  return (
    <section className="relative isolate overflow-hidden bg-[#f2e8d6] px-4 sm:px-6 lg:px-10">
      {/* A soft patch of colour behind the words */}
      <div aria-hidden="true" className="pointer-events-none absolute left-1/2 top-8 -z-10 hidden h-72 w-72 rounded-full bg-primary-soft/55 blur-3xl md:block" />

      {/* Narrow, centred layout so the picture and the words stay close on every screen */}
      <div className="mx-auto grid max-w-5xl grid-cols-1 items-center gap-x-4 md:grid-cols-12 lg:gap-x-8">
        {/* Illustration. Its own background is the same cream as the section, so no frame shows. */}
        <div className="purpose-art pointer-events-none relative mx-auto -mb-4 h-64 w-full max-w-[15rem] md:col-span-5 md:mx-0 md:mb-0 md:h-[26rem] md:max-w-none md:self-end">
          <Image
            src="/images/profile.webp"
            alt={t("purpose_image_alt")}
            fill
            sizes="(min-width: 768px) 400px, 240px"
            className="object-contain object-bottom md:object-[92%_100%]"
          />
        </div>

        <div className="reveal pb-14 md:col-span-7 md:py-14">
          <div className="blob-frame relative mx-auto max-w-[31rem] md:mx-0">
            {/* Tinted shape peeking out behind, for depth */}
            <div aria-hidden="true" className="blob-back absolute inset-0 -z-10 bg-primary-soft" />
            {/* Two small bubbles leading from her to the words */}
            <span aria-hidden="true" className="absolute -left-3 bottom-14 hidden h-5 w-5 rounded-full border-2 border-primary/55 bg-surface-card md:block" />
            <span aria-hidden="true" className="absolute -left-9 bottom-7 hidden h-3 w-3 rounded-full border-2 border-primary/55 bg-surface-card md:block" />

            <div className="blob flex flex-col items-center gap-4 border-2 border-primary/60 bg-surface-card px-9 py-14 text-center shadow-[0_22px_50px_-22px_rgba(150,52,38,0.4)] sm:px-14 sm:py-16 lg:px-16 lg:py-20">
              <span className="inline-flex items-center gap-1.5 rounded-full bg-primary-soft/70 px-3 py-1 text-[11px] font-semibold uppercase tracking-[0.12em] text-primary">
                <Heart size={12} aria-hidden="true" className="fill-current" />
                {t("purpose_eyebrow")}
              </span>
              <h2 className="font-headline text-[1.7rem] font-semibold leading-[1.14] text-balance text-ink lg:text-[2.1rem]">
                {t("purpose_title")}
              </h2>
              {/* A short woven stripe as a divider */}
              <span aria-hidden="true" className="block w-20 overflow-hidden rounded-full">
                <span className="tibeb-divider block" />
              </span>
              <p className="text-pretty leading-relaxed text-ink-soft">{t("purpose_text")}</p>
            </div>
          </div>
        </div>
      </div>
    </section>
  );
}
