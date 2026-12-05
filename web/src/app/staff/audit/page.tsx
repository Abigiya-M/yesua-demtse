"use client";

import { useEffect, useState } from "react";
import { Download, Eye } from "lucide-react";
import { useLanguage, type TextKey } from "@/i18n/LanguageProvider";
import { getAuditLog, type AuditAction, type AuditEntry } from "@/api/client";

const ACTIONS: AuditAction[] = ["viewed", "accepted", "declined", "referred", "consent_given", "consent_revoked"];
const ACTION_STYLE: Record<AuditAction, string> = {
  viewed: "border-line bg-surface-low text-ink",
  accepted: "border-blue-200 bg-blue-50 text-blue-800",
  declined: "border-slate-200 bg-slate-100 text-slate-700",
  referred: "border-purple-200 bg-purple-50 text-purple-800",
  consent_given: "border-emerald-200 bg-emerald-50 text-emerald-800",
  consent_revoked: "border-amber-200 bg-amber-50 text-amber-800",
};
const SURVIVOR = "__survivor__";

// Audit log (PDR 12.2): read-only record of views, decisions and consent changes.
export default function AuditLogPage() {
  const { t, lang } = useLanguage();
  const [entries, setEntries] = useState<AuditEntry[] | null | "error">(null);
  const [date, setDate] = useState("all");
  const [actor, setActor] = useState("all");
  const [action, setAction] = useState("all");

  useEffect(() => {
    let active = true;
    getAuditLog()
      .then((list) => active && setEntries(list))
      .catch(() => active && setEntries("error"));
    return () => {
      active = false;
    };
  }, []);

  const all = Array.isArray(entries) ? entries : [];
  const actors = [...new Set(all.map((e) => e.actor).filter((a): a is string => a !== null))].sort();
  const today = new Date().toDateString();
  const actionText = (a: AuditAction) => t(`audit_${a}` as TextKey);
  const actorText = (e: AuditEntry) => e.actor ?? t("audit_by_survivor");
  const dateTime = (iso: string) =>
    new Intl.DateTimeFormat(lang === "am" ? "am-ET" : "en-GB", { dateStyle: "medium", timeStyle: "short" }).format(new Date(iso));

  const shown = all.filter(
    (e) =>
      (date === "all" || new Date(e.at).toDateString() === today) &&
      (actor === "all" || (actor === SURVIVOR ? e.actor === null : e.actor === actor)) &&
      (action === "all" || e.action === action),
  );

  // Downloads exactly the rows on screen. Values are quoted so a comma cannot break a column.
  function exportCsv() {
    const quote = (v: string) => `"${v.replace(/"/g, '""')}"`;
    const lines = [
      [t("audit_time"), t("audit_actor"), t("audit_action"), t("audit_case")],
      ...shown.map((e) => [new Date(e.at).toISOString(), actorText(e), actionText(e.action), e.case_id]),
    ].map((row) => row.map(quote).join(","));
    const url = URL.createObjectURL(new Blob(["﻿" + lines.join("\r\n")], { type: "text/csv;charset=utf-8" }));
    const link = document.createElement("a");
    link.href = url;
    link.download = "audit-log.csv";
    link.click();
    URL.revokeObjectURL(url);
  }

  const select = "min-h-11 rounded-md border border-outline bg-surface-card px-3 text-[15px] text-ink";
  const label = "flex flex-col gap-1 text-sm font-semibold text-ink";
  const th = "px-4 py-3 text-left text-xs font-semibold uppercase tracking-wide text-ink-soft";
  const td = "px-4 py-3 text-[15px] text-ink";

  return (
    <main className="flex flex-col gap-6">
      <div className="flex flex-wrap items-start justify-between gap-4">
        <div className="flex flex-col gap-1">
          <div className="flex flex-wrap items-center gap-3">
            <h1 className="font-headline text-[2.25rem] font-semibold leading-tight text-ink">{t("audit_title")}</h1>
            <span className="inline-flex items-center gap-1.5 rounded border border-line bg-surface-low px-2.5 py-0.5 text-sm font-semibold text-ink-soft">
              <Eye size={16} aria-hidden="true" />
              {t("audit_readonly")}
            </span>
          </div>
          <p className="text-ink-soft">{t("audit_intro")}</p>
        </div>
        <button
          type="button"
          onClick={exportCsv}
          disabled={shown.length === 0}
          className="inline-flex min-h-11 items-center gap-2 rounded border border-outline bg-surface-card px-4 text-[15px] font-semibold text-ink transition-colors hover:border-primary hover:text-primary disabled:opacity-50"
        >
          <Download size={20} aria-hidden="true" />
          {t("audit_export")}
        </button>
      </div>

      <section aria-label={t("audit_filters")} className="flex flex-wrap items-end gap-3">
        <label className={label}>
          {t("audit_date")}
          <select value={date} onChange={(e) => setDate(e.target.value)} className={select}>
            <option value="all">{t("audit_all_dates")}</option>
            <option value="today">{t("audit_today")}</option>
          </select>
        </label>
        <label className={label}>
          {t("audit_actor")}
          <select value={actor} onChange={(e) => setActor(e.target.value)} className={select}>
            <option value="all">{t("audit_all_actors")}</option>
            {actors.map((a) => (
              <option key={a} value={a}>
                {a}
              </option>
            ))}
            <option value={SURVIVOR}>{t("audit_by_survivor")}</option>
          </select>
        </label>
        <label className={label}>
          {t("audit_action")}
          <select value={action} onChange={(e) => setAction(e.target.value)} className={select}>
            <option value="all">{t("audit_all_actions")}</option>
            {ACTIONS.map((a) => (
              <option key={a} value={a}>
                {actionText(a)}
              </option>
            ))}
          </select>
        </label>
        <button
          type="button"
          onClick={() => {
            setDate("all");
            setActor("all");
            setAction("all");
          }}
          className="min-h-11 rounded-md border border-line px-4 text-[15px] font-semibold text-ink transition-colors hover:border-primary hover:text-primary"
        >
          {t("queue_reset")}
        </button>
      </section>

      <section aria-live="polite" className="overflow-x-auto rounded-lg border border-line bg-surface-card">
        {entries === "error" ? (
          <p role="alert" className="p-5 text-ink">{t("audit_error")}</p>
        ) : entries === null ? (
          <p className="p-5 text-ink-soft">{t("loading")}</p>
        ) : shown.length === 0 ? (
          <p className="p-5 text-ink">{t("audit_empty")}</p>
        ) : (
          <table className="w-full min-w-[640px] border-collapse">
            <thead className="border-b border-line bg-surface-low">
              <tr>
                <th scope="col" className={th}>{t("audit_time")}</th>
                <th scope="col" className={th}>{t("audit_actor")}</th>
                <th scope="col" className={th}>{t("audit_action")}</th>
                <th scope="col" className={th}>{t("audit_case")}</th>
              </tr>
            </thead>
            <tbody>
              {shown.map((e) => (
                <tr key={e.log_id} className="border-b border-line last:border-0">
                  <td className={`${td} whitespace-nowrap tabular-nums`}>{dateTime(e.at)}</td>
                  <td className={td}>{actorText(e)}</td>
                  <td className={td}>
                    <span className={`inline-block rounded border px-2.5 py-0.5 text-sm font-semibold ${ACTION_STYLE[e.action]}`}>
                      {actionText(e.action)}
                    </span>
                  </td>
                  <td className={`${td} break-all text-sm tabular-nums`}>{e.case_id}</td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </section>
    </main>
  );
}
