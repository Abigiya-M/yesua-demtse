"use client";

import Link from "next/link";
import { useLanguage, type TextKey } from "@/i18n/LanguageProvider";
import type { MessageResponse, ReplyOption } from "@/api/client";
import EmergencyCard from "@/components/EmergencyCard";
import { BotAvatar } from "./Avatar";

const OPTION_LINKS: Record<ReplyOption, { href: string; label: TextKey }> = {
  know_rights: { href: "/rights", label: "opt_know_rights" },
  find_shelter: { href: "/shelter", label: "opt_find_shelter" },
  legal_volunteer: { href: "/volunteer", label: "opt_legal_volunteer" },
  get_help: { href: "/help", label: "opt_get_help" },
};

// One reply from the assistant, shown on the left with its avatar.
// On high danger the emergency numbers come first (PDR FR-03).
export default function ReplyCard({
  response,
  id,
  time,
  showOptions,
}: {
  response: MessageResponse;
  id: string;
  time: string;
  showOptions: boolean;
}) {
  const { t } = useLanguage();
  const notSure = response.reply.trim() === "";

  return (
    <div className="message-in flex flex-col gap-3">
      {response.escalate && <EmergencyCard headingId={`${id}-emergency`} />}

      <div className="flex items-end gap-2.5">
        <BotAvatar />
        <div className="flex max-w-[82%] flex-col gap-1">
          <article className="rounded-2xl rounded-bl-md border border-line bg-surface-card px-4 py-3 shadow-[0_6px_18px_-8px_rgba(48,35,31,0.18)]">
            <span className="sr-only">{t("chat_reply")}: </span>
            <p className="text-pretty whitespace-pre-line text-ink">{notSure ? t("chat_not_sure") : response.reply}</p>

            {/* Every information reply carries this label (PDR FR-22, FR-23). */}
            <div className="mt-2.5 flex flex-col gap-1 border-t border-line pt-2.5 text-[13px] text-ink-soft">
              {response.sources.map((s, i) => (
                <span key={i}>
                  {t("source")}: {[s.title, s.article, s.date].filter(Boolean).join(" · ")}
                </span>
              ))}
              <span className="italic">{t("disclaimer")}</span>
            </div>
          </article>
          <span className="pl-2 text-xs text-ink-soft tabular-nums">{time}</span>
        </div>
      </div>

      {showOptions && (
        <div role="group" aria-label={t("chat_options_label")} className="ml-[2.9rem] flex flex-wrap gap-2">
          {(notSure ? (["legal_volunteer"] as ReplyOption[]) : response.options).map((o) => (
            <Link
              key={o}
              href={OPTION_LINKS[o].href}
              className="inline-flex min-h-10 items-center rounded-full border border-primary bg-surface-card px-4 text-sm font-semibold text-primary transition-all duration-200 hover:-translate-y-0.5 hover:bg-primary hover:text-on-primary active:scale-[0.97]"
            >
              {t(OPTION_LINKS[o].label)}
            </Link>
          ))}
        </div>
      )}
    </div>
  );
}
