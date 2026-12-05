"use client";

import Link from "next/link";
import { useState } from "react";
import { ArrowLeft, ShieldCheck } from "lucide-react";
import { useLanguage } from "@/i18n/LanguageProvider";
import { shareWithVolunteer } from "@/api/client";
import { getRequest, getSessionId, setRequest } from "@/lib/session";
import PageHeader from "@/components/PageHeader";
import ConsentList, { approvedFields, emptyConsent, type ConsentState } from "@/components/ConsentList";
import RequestStatus from "@/components/RequestStatus";

// Talk to a legal volunteer (PDR 6.2, FR-09). Nothing is sent before an explicit yes,
// and only the lines she ticked are sent.
export default function LegalVolunteerPage() {
  const { t } = useLanguage();
  const [consent, setConsent] = useState<ConsentState>(emptyConsent);
  const [request, setRequestState] = useState(getRequest);
  const [sending, setSending] = useState(false);
  const [failed, setFailed] = useState(false);

  const approved = approvedFields(consent);
  const count = Object.keys(approved).length;

  async function sayYes() {
    if (count === 0 || sending) return;
    setSending(true);
    setFailed(false);
    try {
      const next = { handoff: await shareWithVolunteer(getSessionId(), approved), shared: approved };
      setRequest(next);
      setRequestState(next);
    } catch {
      setFailed(true);
    } finally {
      setSending(false);
    }
  }

  const backLink = (
    <Link
      href="/"
      className="inline-flex min-h-11 items-center gap-2 self-start text-[15px] font-semibold text-primary underline-offset-4 hover:underline"
    >
      <ArrowLeft size={18} aria-hidden="true" />
      {t("back")}
    </Link>
  );

  return (
    <>
      <PageHeader />
      <main className="mx-auto flex max-w-xl flex-col gap-6 px-4 pb-16 pt-8">
        {request ? (
          <>
            <h1 className="font-headline text-[2.5rem] font-semibold leading-[1.1] text-ink">{t("status_title")}</h1>
            <RequestStatus handoff={request.handoff} shared={request.shared} onWithdrawn={() => setRequest(null)} />
            {backLink}
          </>
        ) : (
          <>
            <div className="flex flex-col gap-2">
              <h1 className="font-headline text-[2.5rem] font-semibold leading-[1.1] text-ink">{t("consent_title")}</h1>
              <p className="text-lg text-ink-soft">{t("consent_intro")}</p>
            </div>

            <ConsentList state={consent} onChange={setConsent} />

            <aside className="flex items-start gap-3 rounded-lg border border-line bg-surface-low p-4 text-ink">
              <ShieldCheck size={22} aria-hidden="true" className="mt-0.5 shrink-0 text-gold" />
              <p>{t("consent_who")}</p>
            </aside>

            <p aria-live="polite" className="font-semibold text-ink">
              {count === 0 ? t("consent_nothing") : `${t("consent_count_before")} ${count} ${t("consent_count_after")}`}
            </p>

            {failed && (
              <p role="alert" className="rounded-lg border border-primary bg-[#fbece6] p-4 text-ink">
                {t("consent_error")}
              </p>
            )}

            <div className="flex flex-col gap-3">
              <button
                type="button"
                onClick={sayYes}
                disabled={count === 0 || sending}
                className="min-h-14 rounded bg-primary px-6 text-base font-semibold text-on-primary transition-colors hover:bg-primary-hover disabled:opacity-50"
              >
                {sending ? t("consent_sending") : t("consent_yes")}
              </button>
              <Link
                href="/"
                className="inline-flex min-h-14 items-center justify-center rounded border border-outline bg-surface-card px-6 text-base font-semibold text-ink transition-colors hover:border-primary hover:text-primary"
              >
                {t("consent_no")}
              </Link>
            </div>
          </>
        )}
      </main>
    </>
  );
}
