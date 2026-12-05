"use client";

import Link from "next/link";
import { useParams } from "next/navigation";
import { useEffect, useState } from "react";
import { ArrowLeft, CheckCircle2, Clock } from "lucide-react";
import { useLanguage, type TextKey } from "@/i18n/LanguageProvider";
import { getCase, updateCase, type Case, type CaseAction, type CaseActivity, type ConsentField } from "@/api/client";
import { CONSENT_FIELDS, useFieldText } from "@/components/ConsentList";
import { LEVEL_LABEL, LEVEL_STYLE, STATUS_LABEL, STATUS_STYLE, formatWait, minutesSince } from "@/components/staff/caseText";

// Labels worded for the responder ("her"), not for the survivor ("you").
const SUMMARY_LABEL: Record<ConsentField, TextKey> = {
  case_type: "queue_case_type",
  region: "queue_region",
  urgency: "detail_urgency",
  contact_method: "detail_reach",
  help_wanted: "detail_help",
};
const ACTIVITY_LABEL: Record<CaseActivity["action"], TextKey> = {
  consent_given: "act_consent_given",
  viewed: "act_viewed",
  accepted: "act_accepted",
  declined: "act_declined",
  referred: "act_referred",
};

// Case detail (PDR 12.2): consented summary, consent record, and accept / decline / refer.
export default function CaseDetailPage() {
  const { id } = useParams<{ id: string }>();
  const { t, lang } = useLanguage();
  const fieldText = useFieldText();
  const [item, setItem] = useState<Case | null | "loading" | "error">("loading");
  const [referring, setReferring] = useState(false);
  const [note, setNote] = useState("");
  const [busy, setBusy] = useState(false);
  const [actionFailed, setActionFailed] = useState(false);

  useEffect(() => {
    let active = true;
    getCase(decodeURIComponent(id))
      .then((c) => active && setItem(c))
      .catch(() => active && setItem("error"));
    return () => {
      active = false;
    };
  }, [id]);

  const dateTime = (iso: string) =>
    new Intl.DateTimeFormat(lang === "am" ? "am-ET" : "en-GB", { dateStyle: "medium", timeStyle: "short" }).format(new Date(iso));

  const back = (
    <Link
      href="/staff/cases"
      className="inline-flex items-center gap-2 self-start text-[15px] font-semibold text-primary underline-offset-4 hover:underline"
    >
      <ArrowLeft size={20} aria-hidden="true" />
      {t("detail_back")}
    </Link>
  );

  if (item === "loading") return <main className="flex flex-col gap-4">{back}<p className="text-ink-soft">{t("loading")}</p></main>;
  if (item === "error" || item === null) {
    return (
      <main className="flex flex-col gap-4">
        {back}
        <p role="alert" className="rounded-lg border border-line bg-surface-card p-5 text-ink">
          {t(item === null ? "detail_not_found" : "queue_error")}
        </p>
      </main>
    );
  }

  const c = item;

  async function act(action: CaseAction) {
    setBusy(true);
    setActionFailed(false);
    try {
      setItem(await updateCase(c.case_id, action, action === "refer" ? note.trim() : ""));
      setReferring(false);
      setNote("");
    } catch {
      setActionFailed(true);
    } finally {
      setBusy(false);
    }
  }

  const card = "flex flex-col gap-4 rounded-lg border border-line bg-surface-card p-5";
  const h2 = "font-headline text-2xl font-semibold text-ink";
  const badge = "inline-block rounded border px-2.5 py-0.5 text-sm font-semibold";
  const button = "min-h-12 rounded px-5 font-semibold transition-colors disabled:opacity-50";
  const secondary = `${button} border border-outline bg-surface-card text-ink hover:border-primary hover:text-primary`;
  const waited = formatWait(minutesSince(c.created_at, Date.now()), t("wait_h"), t("wait_m"));

  return (
    <main className="flex flex-col gap-6">
      {back}

      <section className="flex flex-wrap items-start justify-between gap-4">
        <div className="flex flex-col gap-2">
          <div className="flex flex-wrap items-center gap-3">
            <h1 className="font-headline text-[2.25rem] font-semibold leading-tight text-ink">
              {c.shared.case_type ? fieldText("case_type", c.shared.case_type) : t("queue_not_given")}
            </h1>
            <span className={`${badge} ${LEVEL_STYLE[c.level]}`}>
              {t(LEVEL_LABEL[c.level])} {t("detail_danger")}
            </span>
            <span className={`${badge} ${STATUS_STYLE[c.status]}`}>{t(STATUS_LABEL[c.status])}</span>
          </div>
          <p className="text-ink-soft">{t("detail_only_consented")}</p>
        </div>
        <p className="flex items-center gap-2 rounded-lg border border-line bg-surface-card px-4 py-2.5 font-semibold text-ink tabular-nums">
          <Clock size={20} aria-hidden="true" className="text-gold" />
          {t("detail_waiting")} {waited}
        </p>
      </section>

      <div className="grid grid-cols-1 gap-6 lg:grid-cols-5">
        <section className={`${card} lg:col-span-3`}>
          <h2 className={h2}>{t("detail_summary")}</h2>
          <dl className="flex flex-col divide-y divide-line">
            {CONSENT_FIELDS.map((f) => (
              <div key={f.field} className="grid grid-cols-1 gap-1 py-3 sm:grid-cols-5 sm:gap-4">
                <dt className="text-sm font-semibold text-ink-soft sm:col-span-2">{t(SUMMARY_LABEL[f.field])}</dt>
                <dd className={`sm:col-span-3 ${c.shared[f.field] ? "text-ink" : "italic text-ink-soft"}`}>
                  {c.shared[f.field] ? fieldText(f.field, c.shared[f.field]!) : t("queue_not_given")}
                </dd>
              </div>
            ))}
          </dl>
        </section>

        <section className={`${card} bg-surface-low lg:col-span-2`}>
          <h2 className={h2}>{t("detail_consent_record")}</h2>
          <dl className="flex flex-col gap-3">
            <div>
              <dt className="text-sm font-semibold text-ink-soft">{t("detail_consent_id")}</dt>
              <dd className="break-all text-sm tabular-nums text-ink">{c.consent.consent_id}</dd>
            </div>
            <div>
              <dt className="text-sm font-semibold text-ink-soft">{t("detail_consent_time")}</dt>
              <dd className="text-ink">{dateTime(c.consent.given_at)}</dd>
            </div>
          </dl>
          <div>
            <h3 className="mb-2 text-sm font-semibold text-ink-soft">{t("detail_fields_approved")}</h3>
            <ul className="flex flex-col gap-1.5">
              {CONSENT_FIELDS.filter((f) => c.consent.fields_shared.includes(f.field)).map((f) => (
                <li key={f.field} className="flex items-center gap-2 text-ink">
                  <CheckCircle2 size={20} aria-hidden="true" className="shrink-0 text-[#2e5a44]" />
                  {t(SUMMARY_LABEL[f.field])}
                </li>
              ))}
            </ul>
          </div>
        </section>
      </div>

      <section aria-label={t("detail_actions")} className={card}>
        {c.status === "waiting" ? (
          <>
            <div className="flex flex-wrap gap-3">
              <button type="button" disabled={busy} onClick={() => act("accept")} className={`${button} bg-primary text-on-primary hover:bg-primary-hover`}>
                {t("detail_accept")}
              </button>
              <button type="button" disabled={busy} onClick={() => act("decline")} className={secondary}>
                {t("detail_decline")}
              </button>
              <button type="button" disabled={busy} aria-expanded={referring} onClick={() => setReferring((v) => !v)} className={secondary}>
                {t("detail_refer")}
              </button>
            </div>
            {referring && (
              <div className="flex flex-col gap-2 border-t border-line pt-4">
                <label htmlFor="referral-note" className="font-semibold text-ink">
                  {t("detail_refer_label")}
                </label>
                <textarea
                  id="referral-note"
                  rows={3}
                  maxLength={300}
                  value={note}
                  onChange={(e) => setNote(e.target.value)}
                  aria-describedby="referral-hint"
                  className="rounded-md border border-outline bg-surface px-3 py-2 text-ink"
                />
                <p id="referral-hint" className="text-sm text-ink-soft">
                  {t("detail_refer_hint")}
                </p>
                <div className="flex flex-wrap gap-3">
                  <button
                    type="button"
                    disabled={busy || note.trim() === ""}
                    onClick={() => act("refer")}
                    className={`${button} bg-primary text-on-primary hover:bg-primary-hover`}
                  >
                    {t("detail_send_referral")}
                  </button>
                  <button type="button" disabled={busy} onClick={() => setReferring(false)} className={secondary}>
                    {t("cancel")}
                  </button>
                </div>
              </div>
            )}
          </>
        ) : (
          <p role="status" className="text-ink">
            <span className={`${badge} ${STATUS_STYLE[c.status]} mr-2`}>{t(STATUS_LABEL[c.status])}</span>
            {t("detail_answer_note")}
          </p>
        )}
        {actionFailed && (
          <p role="alert" className="rounded border border-primary bg-[#fbece6] p-3 text-ink">
            {t("detail_action_error")}
          </p>
        )}
      </section>

      <section className={card}>
        <h2 className={h2}>{t("detail_activity")}</h2>
        <ol className="flex flex-col gap-4">
          {[...c.activity].reverse().map((a, i) => (
            <li key={i} className="flex gap-3">
              <span aria-hidden="true" className="mt-2 h-2.5 w-2.5 shrink-0 rounded-full bg-primary" />
              <div>
                <p className="text-ink">
                  {t(ACTIVITY_LABEL[a.action])}
                  {a.note ? `: ${a.note}` : ""}
                </p>
                <p className="text-sm text-ink-soft tabular-nums">{dateTime(a.at)}</p>
              </div>
            </li>
          ))}
        </ol>
      </section>
    </main>
  );
}
