"use client";

import Link from "next/link";
import { useState } from "react";
import { ArrowLeft, Info } from "lucide-react";
import { useLanguage, type TextKey } from "@/i18n/LanguageProvider";
import { getRights, type RightsAnswer, type RightsTopic } from "@/api/client";
import PageHeader from "@/components/PageHeader";

const TOPICS: { value: RightsTopic; label: TextKey }[] = [
  { value: "sexual_violence", label: "consent_case_sexual" },
  { value: "domestic_violence", label: "consent_case_domestic" },
  { value: "sextortion", label: "consent_case_sextortion" },
  { value: "other", label: "consent_case_other" },
];

// Know my rights (PDR 12.1, FR-05): the law in plain words, always with its source and date.
// What she types is sent to get the answer and is not kept in the browser.
export default function KnowMyRightsPage() {
  const { t, lang } = useLanguage();
  const [topic, setTopic] = useState<RightsTopic | null>(null);
  const [text, setText] = useState("");
  const [answer, setAnswer] = useState<RightsAnswer | null>(null);
  const [state, setState] = useState<"idle" | "loading" | "error" | "need_input">("idle");

  async function submit(e: React.FormEvent) {
    e.preventDefault();
    if (!topic && text.trim() === "") return setState("need_input");
    setState("loading");
    setAnswer(null);
    try {
      setAnswer(await getRights(topic, text.trim(), lang));
      setState("idle");
    } catch {
      setState("error");
    }
  }

  const h2 = "font-headline text-2xl font-semibold leading-tight text-ink";
  const chip = (active: boolean) =>
    `min-h-12 rounded-md border px-4 text-left text-[15px] font-semibold transition-colors ${
      active ? "border-primary bg-primary text-on-primary" : "border-outline bg-surface-card text-ink hover:border-primary"
    }`;

  return (
    <>
      <PageHeader />
      <main className="mx-auto flex max-w-xl flex-col gap-6 px-4 pb-16 pt-8">
        <div className="flex flex-col gap-2">
          <h1 className="font-headline text-[2.5rem] font-semibold leading-[1.1] text-ink">{t("rights_title")}</h1>
          <p className="text-lg text-ink-soft">{t("rights_intro")}</p>
        </div>

        <form onSubmit={submit} className="flex flex-col gap-5">
          <fieldset className="flex flex-col gap-2">
            <legend className="mb-2 font-semibold text-ink">{t("rights_topic")}</legend>
            <div className="grid grid-cols-1 gap-2 sm:grid-cols-2">
              {TOPICS.map((x) => (
                <button
                  key={x.value}
                  type="button"
                  aria-pressed={topic === x.value}
                  onClick={() => {
                    setTopic(topic === x.value ? null : x.value);
                    setState("idle");
                  }}
                  className={chip(topic === x.value)}
                >
                  {t(x.label)}
                </button>
              ))}
            </div>
          </fieldset>

          <div className="flex flex-col gap-1.5">
            <label htmlFor="rights-text" className="font-semibold text-ink">
              {t("rights_describe")}
            </label>
            <textarea
              id="rights-text"
              rows={4}
              maxLength={1000}
              value={text}
              autoComplete="off"
              onChange={(e) => {
                setText(e.target.value);
                setState("idle");
              }}
              aria-describedby="rights-hint"
              className="rounded-md border border-outline bg-surface-card px-3 py-2.5 text-ink"
            />
            <p id="rights-hint" className="text-sm text-ink-soft">
              {t("rights_describe_hint")}
            </p>
          </div>

          <button
            type="submit"
            disabled={state === "loading"}
            className="min-h-14 rounded bg-primary px-6 text-base font-semibold text-on-primary transition-colors hover:bg-primary-hover disabled:opacity-50"
          >
            {state === "loading" ? t("loading") : t("rights_submit")}
          </button>
        </form>

        <div aria-live="polite" className="flex flex-col gap-4">
          {state === "need_input" && <p className="font-semibold text-ink">{t("rights_need_input")}</p>}
          {state === "error" && (
            <p role="alert" className="rounded-lg border border-primary bg-[#fbece6] p-4 text-ink">
              {t("rights_error")}
            </p>
          )}

          {answer && !answer.found && (
            <section className="flex flex-col gap-4 rounded-lg border border-line bg-surface-card p-5">
              <h2 className={h2}>{t("rights_not_found_title")}</h2>
              <p className="text-ink-soft">{t("rights_not_found_text")}</p>
              <Link
                href="/volunteer"
                className="inline-flex min-h-14 items-center justify-center rounded bg-primary px-6 font-semibold text-on-primary transition-colors hover:bg-primary-hover"
              >
                {t("opt_legal_volunteer")}
              </Link>
            </section>
          )}

          {answer?.found && (
            <section className="flex flex-col gap-5 rounded-lg border border-line bg-surface-card p-5 shadow-[0_6px_20px_-6px_rgba(48,35,31,0.08)]">
              {answer.sample && (
                <p className="flex items-start gap-3 rounded-lg border border-gold-light bg-[#f6eedb] p-4 text-ink">
                  <Info size={20} aria-hidden="true" className="mt-1 shrink-0 text-gold" />
                  <span>{t("rights_sample")}</span>
                </p>
              )}
              <div className="flex flex-col gap-2">
                <h2 className={h2}>{t("rights_is_crime")}</h2>
                <p className="text-ink">{answer.is_crime}</p>
              </div>
              <div className="flex flex-col gap-2">
                <h2 className={h2}>{t("rights_your_rights")}</h2>
                <ul className="flex list-disc flex-col gap-1.5 pl-5 text-ink">
                  {answer.rights.map((r, i) => (
                    <li key={i}>{r}</li>
                  ))}
                </ul>
              </div>
              <div className="flex flex-col gap-2">
                <h2 className={h2}>{t("rights_next")}</h2>
                <ol className="flex list-decimal flex-col gap-1.5 pl-5 text-ink">
                  {answer.next_steps.map((r, i) => (
                    <li key={i}>{r}</li>
                  ))}
                </ol>
              </div>
              <div className="flex flex-col gap-1.5 border-t border-line pt-4 text-sm text-ink-soft">
                <h2 className="font-semibold text-ink">{t("rights_sources")}</h2>
                {answer.sources.map((s, i) => (
                  <p key={i}>
                    {t("source")}: {[s.title, s.article, s.date].filter(Boolean).join(" · ")}
                  </p>
                ))}
                <p className="italic">{t("disclaimer")}</p>
              </div>
              <Link
                href="/volunteer"
                className="inline-flex min-h-12 items-center justify-center rounded border border-outline bg-surface-card px-6 font-semibold text-ink transition-colors hover:border-primary hover:text-primary"
              >
                {t("opt_legal_volunteer")}
              </Link>
            </section>
          )}
        </div>

        <Link
          href="/"
          className="inline-flex min-h-11 items-center gap-2 self-start text-[15px] font-semibold text-primary underline-offset-4 hover:underline"
        >
          <ArrowLeft size={18} aria-hidden="true" />
          {t("back")}
        </Link>
      </main>
    </>
  );
}
