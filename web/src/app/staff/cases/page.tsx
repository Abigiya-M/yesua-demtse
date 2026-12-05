"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { useLanguage } from "@/i18n/LanguageProvider";
import { getCases, type Case, type CaseStatus, type DangerLevel } from "@/api/client";
import { useFieldText } from "@/components/ConsentList";
import {
  LEVEL_LABEL,
  LEVEL_ORDER,
  LEVEL_STYLE,
  STATUS_LABEL,
  STATUS_STYLE,
  formatWait,
  minutesSince,
} from "@/components/staff/caseText";

const LEVELS: DangerLevel[] = ["high", "medium", "low"];
const STATUSES: CaseStatus[] = ["waiting", "accepted", "referred", "declined"];
const REGIONS = ["addis_ababa", "adama", "other"];
const REFRESH_MS = 10000;

// Case queue (PDR FR-10): sorted by danger, then by longest waiting time.
export default function CaseQueuePage() {
  const { t } = useLanguage();
  const fieldText = useFieldText();
  const [cases, setCases] = useState<Case[] | null>(null);
  const [failed, setFailed] = useState(false);
  const [now, setNow] = useState(() => Date.now());
  const [level, setLevel] = useState("all");
  const [region, setRegion] = useState("all");
  const [status, setStatus] = useState("all");

  useEffect(() => {
    let active = true;
    const load = () =>
      getCases()
        .then((list) => {
          if (!active) return;
          setCases(list);
          setFailed(false);
          setNow(Date.now());
        })
        .catch(() => active && setFailed(true));
    load();
    const timer = setInterval(load, REFRESH_MS); // new cases appear without a reload
    return () => {
      active = false;
      clearInterval(timer);
    };
  }, []);

  const all = cases ?? [];
  const waiting = all.filter((c) => c.status === "waiting");
  const longest = waiting.reduce((max, c) => Math.max(max, minutesSince(c.created_at, now)), 0);
  const wait = (c: Case) => formatWait(minutesSince(c.created_at, now), t("wait_h"), t("wait_m"));

  const shown = all
    .filter(
      (c) =>
        (level === "all" || c.level === level) &&
        (region === "all" || c.shared.region === region) &&
        (status === "all" || c.status === status),
    )
    .sort((a, b) => LEVEL_ORDER[a.level] - LEVEL_ORDER[b.level] || a.created_at.localeCompare(b.created_at));

  const tiles = [
    { label: t("queue_waiting_now"), value: String(waiting.length) },
    { label: t("queue_high"), value: String(waiting.filter((c) => c.level === "high").length) },
    { label: t("queue_longest"), value: waiting.length ? formatWait(longest, t("wait_h"), t("wait_m")) : t("none") },
  ];

  const select = "min-h-11 rounded-md border border-outline bg-surface-card px-3 text-[15px] text-ink";
  const badge = "inline-block rounded border px-2.5 py-0.5 text-sm font-semibold";
  const th = "px-4 py-3 text-left text-xs font-semibold uppercase tracking-wide text-ink-soft";
  const td = "px-4 py-3.5 text-[15px] text-ink";

  return (
    <main className="flex flex-col gap-6">
      <div className="flex flex-col gap-1">
        <h1 className="font-headline text-[2.25rem] font-semibold leading-tight text-ink">{t("queue_title")}</h1>
        <p className="text-ink-soft">{t("queue_intro")}</p>
      </div>

      <section aria-label={t("queue_title")} className="grid grid-cols-1 gap-3 sm:grid-cols-3">
        {tiles.map((tile) => (
          <div key={tile.label} className="rounded-lg border border-line bg-surface-card p-4">
            <p className="text-sm text-ink-soft">{tile.label}</p>
            <p className="text-[2rem] font-bold leading-tight text-ink tabular-nums">{cases ? tile.value : "–"}</p>
          </div>
        ))}
      </section>

      <section aria-label={t("queue_filters")} className="flex flex-wrap items-end gap-3">
        <label className="flex flex-col gap-1 text-sm font-semibold text-ink">
          {t("queue_danger")}
          <select value={level} onChange={(e) => setLevel(e.target.value)} className={select}>
            <option value="all">{t("queue_all_levels")}</option>
            {LEVELS.map((l) => (
              <option key={l} value={l}>
                {t(LEVEL_LABEL[l])}
              </option>
            ))}
          </select>
        </label>
        <label className="flex flex-col gap-1 text-sm font-semibold text-ink">
          {t("queue_region")}
          <select value={region} onChange={(e) => setRegion(e.target.value)} className={select}>
            <option value="all">{t("queue_all_regions")}</option>
            {REGIONS.map((r) => (
              <option key={r} value={r}>
                {fieldText("region", r)}
              </option>
            ))}
          </select>
        </label>
        <label className="flex flex-col gap-1 text-sm font-semibold text-ink">
          {t("queue_status")}
          <select value={status} onChange={(e) => setStatus(e.target.value)} className={select}>
            <option value="all">{t("queue_all_statuses")}</option>
            {STATUSES.map((s) => (
              <option key={s} value={s}>
                {t(STATUS_LABEL[s])}
              </option>
            ))}
          </select>
        </label>
        <button
          type="button"
          onClick={() => {
            setLevel("all");
            setRegion("all");
            setStatus("all");
          }}
          className="min-h-11 rounded-md border border-line px-4 text-[15px] font-semibold text-ink transition-colors hover:border-primary hover:text-primary"
        >
          {t("queue_reset")}
        </button>
      </section>

      <section aria-live="polite" className="overflow-x-auto rounded-lg border border-line bg-surface-card">
        {failed && cases === null ? (
          <p role="alert" className="p-5 text-ink">
            {t("queue_error")}
          </p>
        ) : cases === null ? (
          <p className="p-5 text-ink-soft">{t("loading")}</p>
        ) : shown.length === 0 ? (
          <p className="p-5 text-ink">{t("queue_empty")}</p>
        ) : (
          <table className="w-full min-w-[640px] border-collapse">
            <thead className="border-b border-line bg-surface-low">
              <tr>
                <th scope="col" className={th}>{t("queue_danger")}</th>
                <th scope="col" className={th}>{t("queue_case_type")}</th>
                <th scope="col" className={th}>{t("queue_region")}</th>
                <th scope="col" className={th}>{t("queue_waiting_time")}</th>
                <th scope="col" className={th}>{t("queue_status")}</th>
              </tr>
            </thead>
            <tbody>
              {shown.map((c) => (
                <tr key={c.case_id} className="border-b border-line last:border-0 hover:bg-surface-low">
                  <td className={td}>
                    <span className={`${badge} ${LEVEL_STYLE[c.level]}`}>{t(LEVEL_LABEL[c.level])}</span>
                  </td>
                  <td className={td}>
                    <Link
                      href={`/staff/cases/${encodeURIComponent(c.case_id)}`}
                      aria-label={`${t("queue_open")}: ${c.shared.case_type ? fieldText("case_type", c.shared.case_type) : t("queue_not_given")}`}
                      className="font-semibold text-primary underline-offset-4 hover:underline"
                    >
                      {c.shared.case_type ? fieldText("case_type", c.shared.case_type) : t("queue_not_given")}
                    </Link>
                  </td>
                  <td className={td}>{c.shared.region ? fieldText("region", c.shared.region) : t("queue_not_given")}</td>
                  <td className={`${td} tabular-nums`}>{wait(c)}</td>
                  <td className={td}>
                    <span className={`${badge} ${STATUS_STYLE[c.status]}`}>{t(STATUS_LABEL[c.status])}</span>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </section>
    </main>
  );
}
