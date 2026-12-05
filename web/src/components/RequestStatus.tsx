"use client";

import { useState } from "react";
import { Check, Info } from "lucide-react";
import { useLanguage, type TextKey } from "@/i18n/LanguageProvider";
import { USE_MOCKS, getHandoffStatus, revokeConsent, type Handoff, type HandoffStatus, type SharedFields } from "@/api/client";
import { CONSENT_FIELDS, useFieldText } from "./ConsentList";

const STEPS: TextKey[] = ["status_step_sent", "status_step_seen", "status_step_answered"];
const STEP_REACHED: Record<HandoffStatus, number> = { sent: 1, seen: 2, accepted: 3, declined: 3, referred: 3 };
const ANSWER: Partial<Record<HandoffStatus, TextKey>> = {
  accepted: "status_accepted",
  declined: "status_declined",
  referred: "status_referred",
};

// Status of her request after she said yes (PDR 6.2, FR-11), with a way to withdraw consent.
export default function RequestStatus({
  handoff,
  shared,
  onWithdrawn,
}: {
  handoff: Handoff;
  shared: SharedFields;
  onWithdrawn: () => void;
}) {
  const { t } = useLanguage();
  const fieldText = useFieldText();
  const [status, setStatus] = useState<HandoffStatus>(handoff.status);
  const [busy, setBusy] = useState(false);
  const [failed, setFailed] = useState(false);
  const [withdrawn, setWithdrawn] = useState(false);

  async function run(action: () => Promise<void>) {
    setBusy(true);
    setFailed(false);
    try {
      await action();
    } catch {
      setFailed(true);
    } finally {
      setBusy(false);
    }
  }

  if (withdrawn) {
    return (
      <p role="status" className="rounded-lg border border-line bg-surface-card p-5 text-ink">
        {t("status_withdrawn")}
      </p>
    );
  }

  const reached = STEP_REACHED[status];
  const answer = ANSWER[status];

  return (
    <div className="flex flex-col gap-6">
      {USE_MOCKS && (
        <p className="flex items-start gap-3 rounded-lg border border-gold-light bg-[#f6eedb] p-4 text-ink">
          <Info size={20} aria-hidden="true" className="mt-1 shrink-0 text-gold" />
          <span>{t("status_demo")}</span>
        </p>
      )}

      <ol className="flex flex-col rounded-lg border border-line bg-surface-card p-5">
        {STEPS.map((step, i) => {
          const done = i < reached;
          return (
            <li key={step} className="flex gap-4" aria-current={i === reached - 1 ? "step" : undefined}>
              <div className="flex flex-col items-center">
                <span
                  className={`flex h-8 w-8 items-center justify-center rounded-full border-2 text-sm font-bold ${
                    done ? "border-primary bg-primary text-on-primary" : "border-line bg-surface text-ink-soft"
                  }`}
                >
                  {done ? <Check size={16} aria-hidden="true" /> : i + 1}
                </span>
                {i < STEPS.length - 1 && <span className={`w-0.5 flex-1 ${i < reached - 1 ? "bg-primary" : "bg-line"}`} />}
              </div>
              <span className={`pb-6 pt-1 ${done ? "font-semibold text-ink" : "text-ink-soft"}`}>{t(step)}</span>
            </li>
          );
        })}
      </ol>

      <p role="status" className="text-lg text-ink">
        {answer ? t(answer) : t("status_waiting")}
      </p>

      <section className="rounded-lg border border-line bg-surface-low p-5">
        <h2 className="mb-3 font-semibold text-ink">{t("status_shared")}</h2>
        <dl className="flex flex-col gap-2">
          {CONSENT_FIELDS.filter((f) => shared[f.field]).map((f) => (
            <div key={f.field}>
              <dt className="text-sm text-ink-soft">{t(f.label)}</dt>
              <dd className="text-ink">{fieldText(f.field, shared[f.field]!)}</dd>
            </div>
          ))}
        </dl>
      </section>

      {failed && (
        <p role="alert" className="rounded-lg border border-primary bg-[#fbece6] p-4 text-ink">
          {t("consent_error")}
        </p>
      )}

      <div className="flex flex-col gap-3">
        <button
          type="button"
          disabled={busy}
          onClick={() => run(async () => setStatus(await getHandoffStatus(handoff.case_id)))}
          className="min-h-14 rounded border border-outline bg-surface-card px-6 font-semibold text-ink transition-colors hover:border-primary hover:text-primary disabled:opacity-50"
        >
          {t("status_check")}
        </button>
        <button
          type="button"
          disabled={busy}
          onClick={() =>
            run(async () => {
              await revokeConsent(handoff.consent_id);
              setWithdrawn(true);
              onWithdrawn();
            })
          }
          className="min-h-11 self-start text-[15px] font-semibold text-primary underline underline-offset-4 disabled:opacity-50"
        >
          {t("status_withdraw")}
        </button>
      </div>
    </div>
  );
}
