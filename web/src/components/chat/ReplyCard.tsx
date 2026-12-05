"use client";

import Link from "next/link";
import { useLanguage, type TextKey } from "@/i18n/LanguageProvider";
import type { MessageResponse, ReplyOption } from "@/api/client";
import EmergencyCard from "@/components/EmergencyCard";

const OPTION_LINKS: Record<ReplyOption, { href: string; label: TextKey }> = {
  know_rights: { href: "/rights", label: "opt_know_rights" },
  find_shelter: { href: "/shelter", label: "opt_find_shelter" },
  legal_volunteer: { href: "/volunteer", label: "opt_legal_volunteer" },
  get_help: { href: "/help", label: "opt_get_help" },
};

// One reply from the system. On high danger the emergency numbers come first (PDR FR-03).
export default function ReplyCard({
  response,
  id,
  showOptions,
}: {
  response: MessageResponse;
  id: string;
  showOptions: boolean;
}) {
  const { t } = useLanguage();
  const notSure = response.reply.trim() === "";

  return (
    <div className="flex flex-col gap-3">
      {response.escalate && <EmergencyCard headingId={`${id}-emergency`} />}

      <div className="flex justify-start">
        <article className="max-w-[92%] rounded-lg rounded-bl-sm border border-line bg-surface-card p-4 shadow-[0_6px_20px_-6px_rgba(48,35,31,0.08)]">
          <span className="sr-only">{t("chat_reply")}: </span>
          <p className="text-pretty whitespace-pre-line text-ink">{notSure ? t("chat_not_sure") : response.reply}</p>

          {/* Every information reply carries this label (PDR FR-22, FR-23). */}
          <div className="mt-3 flex flex-col gap-1 border-t border-line pt-3 text-sm text-ink-soft">
            {response.sources.map((s, i) => (
              <span key={i}>
                {t("source")}: {[s.title, s.article, s.date].filter(Boolean).join(" · ")}
              </span>
            ))}
            <span className="italic">{t("disclaimer")}</span>
          </div>
        </article>
      </div>

      {showOptions && (
        <div role="group" aria-label={t("chat_options_label")} className="flex flex-wrap gap-2">
          {(notSure ? (["legal_volunteer"] as ReplyOption[]) : response.options).map((o) => (
            <Link
              key={o}
              href={OPTION_LINKS[o].href}
              className="inline-flex min-h-11 items-center rounded-full border border-primary bg-surface-card px-4 text-[15px] font-semibold text-primary transition-colors hover:bg-primary hover:text-on-primary"
            >
              {t(OPTION_LINKS[o].label)}
            </Link>
          ))}
        </div>
      )}
    </div>
  );
}
