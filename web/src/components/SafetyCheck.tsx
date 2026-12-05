"use client";

import { useState } from "react";
import { ArrowRight } from "lucide-react";
import { useLanguage, type TextKey } from "@/i18n/LanguageProvider";
import EmergencyCard from "./EmergencyCard";

type Answer = "yes" | "no" | "unsure";

// VERIFY: questions and rules must be reviewed by a GBV expert before the demo (PDR section 18).
// `unsafe` lists the answers that mean she may be in danger. A fixed rule decides, not AI.
// "Not sure" always counts as possible danger: the rule can only raise the level.
const QUESTIONS: { key: TextKey; unsafe: Answer[] }[] = [
  { key: "check_q1", unsafe: ["no", "unsure"] },
  { key: "check_q2", unsafe: ["yes", "unsure"] },
  { key: "check_q3", unsafe: ["yes", "unsure"] },
];

const OPTIONS: { value: Answer; label: TextKey }[] = [
  { value: "yes", label: "check_yes" },
  { value: "no", label: "check_no" },
  { value: "unsure", label: "check_unsure" },
];

// Short safety check, one question at a time. Answers stay in memory only and are never saved or sent.
export default function SafetyCheck() {
  const { t } = useLanguage();
  const [answers, setAnswers] = useState<Answer[]>([]);

  const total = QUESTIONS.length;
  const step = answers.length;
  const done = step >= total;
  const urgent = answers.some((a, i) => QUESTIONS[i].unsafe.includes(a));

  return (
    <section
      aria-labelledby="check-heading"
      className="flex flex-col gap-5 rounded-lg border border-line bg-surface-card p-5 shadow-[0_6px_20px_-6px_rgba(48,35,31,0.08)]"
    >
      <div className="flex flex-col gap-2">
        <div className="flex items-center justify-between text-sm font-semibold">
          <span id="check-heading" className="uppercase tracking-wide text-primary">
            {t("check_label")}
          </span>
          <span className="text-ink-soft">
            {Math.min(step + 1, total)} {t("check_of")} {total}
          </span>
        </div>
        <div
          role="progressbar"
          aria-valuemin={0}
          aria-valuemax={total}
          aria-valuenow={Math.min(step + 1, total)}
          aria-labelledby="check-heading"
          className="h-1.5 overflow-hidden rounded-full bg-cream"
        >
          <div
            className="h-full rounded-full bg-primary transition-[width] duration-300"
            style={{ width: `${(Math.min(step + 1, total) / total) * 100}%` }}
          />
        </div>
      </div>

      {!done ? (
        <div className="flex flex-col gap-4" aria-live="polite">
          <h3 className="font-headline text-[1.75rem] font-semibold leading-tight text-ink">
            {t(QUESTIONS[step].key)}
          </h3>
          <div className="flex flex-col gap-3">
            {OPTIONS.map((o) => (
              <button
                key={o.value}
                type="button"
                onClick={() => setAnswers((prev) => [...prev, o.value])}
                className="flex min-h-14 items-center justify-between rounded-md border border-outline bg-surface px-5 text-left text-lg font-semibold text-ink transition-colors hover:border-primary hover:bg-surface-low hover:text-primary"
              >
                {t(o.label)}
                <ArrowRight size={20} aria-hidden="true" />
              </button>
            ))}
          </div>
        </div>
      ) : (
        <div className="flex flex-col gap-4" aria-live="polite">
          <h3 className="font-headline text-[1.75rem] font-semibold leading-tight text-ink">
            {t("check_done_title")}
          </h3>
          <p className="text-ink-soft">{t(urgent ? "check_done_urgent" : "check_done_calm")}</p>
          {urgent && <EmergencyCard headingId="check-emergency-heading" />}
          <button
            type="button"
            onClick={() => setAnswers([])}
            className="min-h-11 self-start rounded border border-line px-4 text-[15px] font-semibold text-ink transition-colors hover:border-primary hover:text-primary"
          >
            {t("check_again")}
          </button>
        </div>
      )}

      <p className="text-sm text-ink-soft">{t("check_privacy")}</p>
    </section>
  );
}
