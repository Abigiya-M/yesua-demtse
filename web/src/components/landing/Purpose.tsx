"use client";

import Image from "next/image";
import { Heart } from "lucide-react";
import { useLanguage } from "@/i18n/LanguageProvider";

// "You are not alone": the woman on the left looks toward the words, which sit in a speech
// bubble right beside her, with its tail pointing at her, as something she is saying.
export default function Purpose() {
  const { t } = useLanguage();

  return (
    <section className="relative isolate overflow-hidden bg-[#f2e8d6] px-4 sm:px-6 lg:px-10">
      {/* Same width as the other sections of the page */}
      <div className="mx-auto grid max-w-[88rem] grid-cols-1 items-center md:grid-cols-12">
        {/* Illustration. Its own background is the same cream as the section, so no frame shows. */}
        <div className="purpose-art pointer-events-none relative mx-auto h-80 w-full max-w-[18rem] md:col-span-5 md:mx-0 md:h-[30rem] md:max-w-none md:self-end lg:h-[36rem]">
          <Image
            src="/images/profile.webp"
            alt={t("purpose_image_alt")}
            fill
            sizes="(min-width: 1024px) 420px, (min-width: 768px) 340px, 290px"
            className="object-contain object-bottom md:object-right-bottom"
          />
        </div>

        <div className="reveal pb-14 pt-3 md:col-span-7 md:py-12">
          <div className="relative mx-auto max-w-[32rem] md:mx-0 md:-ml-2 lg:max-w-[38rem]">
            <div className="blob flex flex-col items-center gap-4 border-2 border-primary/60 bg-surface-card px-9 py-14 text-center shadow-[0_22px_50px_-22px_rgba(150,52,38,0.4)] sm:px-14 sm:py-16 lg:px-20 lg:py-20">
              <span className="inline-flex items-center gap-1.5 rounded-full bg-primary-soft/70 px-3 py-1 text-[11px] font-semibold uppercase tracking-[0.12em] text-primary">
                <Heart size={12} aria-hidden="true" className="fill-current" />
                {t("purpose_eyebrow")}
              </span>
              <h2 className="font-headline text-[1.7rem] font-semibold leading-[1.14] text-balance text-ink lg:text-[2.4rem]">
                {t("purpose_title")}
              </h2>
              {/* A short woven stripe as a divider */}
              <span aria-hidden="true" className="block w-20 overflow-hidden rounded-full">
                <span className="tibeb-divider block" />
              </span>
              <p className="text-pretty leading-relaxed text-ink-soft lg:text-lg">{t("purpose_text")}</p>
            </div>

            {/* Tail of the speech bubble: it points up at her on phones, and left at her from tablets up.
                Each sits where the curved outline touches the edge of the box. */}
            <span aria-hidden="true" className="absolute left-[66%] top-0 h-5 w-5 -translate-x-1/2 -translate-y-1/2 rotate-45 rounded-tl-sm border-l-2 border-t-2 border-primary/60 bg-surface-card md:hidden" />
            <span aria-hidden="true" className="absolute left-0 top-[42%] hidden h-6 w-6 -translate-x-1/2 -translate-y-1/2 rotate-45 rounded-bl-sm border-b-2 border-l-2 border-primary/60 bg-surface-card md:block" />
          </div>
        </div>
      </div>
    </section>
  );
}
