"use client";

import { useState, type CSSProperties } from "react";
import { Info, LogOut, ShieldCheck, UserRoundX, type LucideIcon } from "lucide-react";
import { useLanguage, type TextKey } from "@/i18n/LanguageProvider";

// Privacy promises from PDR section 14. Each one must stay true in the product.
// Every card has its own colour: it tints the front and fills the back.
const CARDS: { icon: LucideIcon; title: TextKey; text: TextKey; color: string }[] = [
  { icon: UserRoundX, title: "safety_1_title", text: "safety_1_text", color: "#963426" },
  { icon: ShieldCheck, title: "safety_2_title", text: "safety_2_text", color: "#7a5a1e" },
  { icon: LogOut, title: "safety_3_title", text: "safety_3_text", color: "#2e5a44" },
];

export default function SafetyCards() {
  const { t } = useLanguage();
  const [flipped, setFlipped] = useState<boolean[]>(() => CARDS.map(() => false));
  const toggle = (i: number) => setFlipped((f) => f.map((v, k) => (k === i ? !v : v)));

  return (
    <section id="safety" className="border-t border-line bg-surface-card px-4 py-16 sm:px-6 lg:px-10 lg:py-20">
      <div className="mx-auto flex max-w-[88rem] flex-col gap-10">
        <div className="reveal flex flex-col items-center gap-3 text-center">
          <span className="text-[11px] font-semibold uppercase tracking-[0.11em] text-primary">{t("safety_eyebrow")}</span>
          <h2 className="font-headline text-[2rem] font-semibold leading-[1.12] tracking-tight text-ink lg:text-5xl">{t("safety_title")}</h2>
          <p className="text-ink-soft">{t("safety_hint")}</p>
        </div>

        <div className="mx-auto grid w-full max-w-5xl grid-cols-1 gap-6 md:grid-cols-3">
          {CARDS.map((c, i) => (
            <div key={c.title} className="reveal">
              {/* One button per card. Pointing at it turns it over and moving away turns it back (see .flip in globals.css).
                  A tap, Enter or Space also turns it, for touch screens and keyboards. */}
              <button
                type="button"
                aria-pressed={flipped[i]}
                onClick={() => toggle(i)}
                onMouseLeave={() => flipped[i] && toggle(i)}
                style={{ "--c": c.color } as CSSProperties}
                className="flip block h-80 w-full rounded-3xl text-left"
              >
                <div className="flip-inner">
                  {/* Front: icon and title, centred, with a tinted corner */}
                  <div
                    aria-hidden={flipped[i]}
                    className="flip-face flex flex-col items-center justify-center gap-5 overflow-hidden rounded-3xl border border-line bg-surface-card px-6 text-center shadow-[0_14px_34px_-18px_rgba(48,35,31,0.35)]"
                  >
                    <span
                      aria-hidden="true"
                      className="absolute -bottom-10 -right-10 h-36 w-36 rounded-full bg-[color-mix(in_srgb,var(--c)_14%,white)]"
                    />
                    <span className="relative flex h-24 w-24 items-center justify-center rounded-3xl bg-[color-mix(in_srgb,var(--c)_12%,white)] text-[var(--c)]">
                      <c.icon size={40} aria-hidden="true" />
                    </span>
                    <span className="relative font-headline text-2xl font-semibold leading-tight text-balance text-[var(--c)] lg:text-[1.75rem]">{t(c.title)}</span>
                  </div>

                  {/* Back: the description, on the card's own colour */}
                  <div
                    aria-hidden={!flipped[i]}
                    className="flip-face flip-back flex flex-col items-center justify-center gap-4 rounded-3xl bg-[var(--c)] px-5 text-center lg:gap-5 lg:px-7 text-on-primary shadow-[0_24px_44px_-18px_rgba(48,35,31,0.55)]"
                  >
                    <c.icon size={40} aria-hidden="true" className="opacity-80" />
                    <span className="text-base font-semibold leading-relaxed text-pretty lg:text-lg">{t(c.text)}</span>
                  </div>
                </div>
              </button>
            </div>
          ))}
        </div>

        {/* Honest limit: the PDR says never promise perfect anonymity. */}
        <p className="reveal mx-auto flex max-w-5xl items-start gap-2.5 rounded-xl border border-line bg-surface px-4 py-3 text-[15px] text-ink-soft">
          <Info size={20} aria-hidden="true" className="mt-0.5 shrink-0 text-gold" />
          <span>{t("safety_limit")}</span>
        </p>
      </div>
    </section>
  );
}
