"use client";

import { useEffect, useState } from "react";
import { ShieldCheck } from "lucide-react";
import { useLanguage, type TextKey } from "@/i18n/LanguageProvider";
import { getInsights, type Insights } from "@/api/client";
import { formatWait } from "@/components/staff/caseText";
import CasesChart from "@/components/staff/CasesChart";

// Anonymous dashboard (PDR 12.3, FR-15): aggregated counts only, never a single case.
export default function DashboardPage() {
  const { t, lang } = useLanguage();
  const [data, setData] = useState<Insights | null | "error">(null);

  useEffect(() => {
    let active = true;
    getInsights(lang)
      .then((d) => active && setData(d))
      .catch(() => active && setData("error"));
    return () => {
      active = false;
    };
  }, [lang]);

  const title = (
    <div className="flex flex-col gap-1">
      <h1 className="font-headline text-[2.25rem] font-semibold leading-tight text-ink">{t("insights_title")}</h1>
      <p className="max-w-3xl text-ink-soft">{t("insights_intro")}</p>
    </div>
  );

  if (data === null) return <main className="flex flex-col gap-6">{title}<p className="text-ink-soft">{t("loading")}</p></main>;
  if (data === "error") {
    return (
      <main className="flex flex-col gap-6">
        {title}
        <p role="alert" className="rounded-lg border border-line bg-surface-card p-5 text-ink">{t("insights_error")}</p>
      </main>
    );
  }

  const percent = (share: number) => `${Math.round(share * 100)}%`;
  const tiles = [
    { label: t("kpi_cases"), value: data.kpis.cases.toLocaleString("en-GB") },
    { label: t("kpi_median"), value: formatWait(data.kpis.median_minutes_to_referral, t("wait_h"), t("wait_m")) },
    { label: t("kpi_failed"), value: percent(data.kpis.failed_referral_share) },
  ];
  const shares = data.failed_by_region
    .map((r) => ({ ...r, share: r.failed / r.referrals }))
    .sort((a, b) => b.share - a.share);
  const maxShare = Math.max(0.01, ...shares.map((s) => s.share));

  const card = "flex flex-col gap-4 rounded-lg border border-line bg-surface-card p-5";
  const h2 = "font-headline text-2xl font-semibold text-ink";
  const h3 = "text-sm font-semibold uppercase tracking-wide text-ink-soft";
  const th = "py-2 pr-3 text-left text-xs font-semibold uppercase tracking-wide text-ink-soft";
  const td = "py-2.5 pr-3 text-[15px] text-ink";

  return (
    <main className="flex flex-col gap-6">
      {title}

      <section aria-label={t("insights_title")} className="grid grid-cols-1 gap-3 sm:grid-cols-3">
        {tiles.map((tile) => (
          <div key={tile.label} className="rounded-lg border border-line bg-surface-card p-4">
            <p className="text-sm text-ink-soft">{tile.label}</p>
            <p className="text-[2rem] font-bold leading-tight text-ink tabular-nums">{tile.value}</p>
          </div>
        ))}
      </section>

      <section className={card}>
        <h2 className={h2}>{t("chart_title")}</h2>
        <CasesChart rows={data.by_region_type} />
      </section>

      <section className={card}>
        <h2 className={h2}>{t("gaps_title")}</h2>
        <div className="grid grid-cols-1 gap-8 lg:grid-cols-2">
          <div className="flex flex-col gap-3">
            <h3 className={h3}>{t("gaps_share_title")}</h3>
            {/* One measure, one colour: bar length carries the value, the label states it. */}
            <ul className="flex flex-col gap-2.5">
              {shares.map((s) => (
                <li key={s.region} className="grid grid-cols-[6.5rem_1fr] items-center gap-3">
                  <span className="text-sm text-ink">{t(`region_${s.region}` as TextKey)}</span>
                  <span className="flex items-center gap-2">
                    <span
                      aria-hidden="true"
                      className="h-5 rounded-r bg-primary"
                      style={{ width: `${(s.share / maxShare) * 78}%` }}
                    />
                    <span className="text-sm font-semibold text-ink tabular-nums">{percent(s.share)}</span>
                    <span className="text-sm text-ink-soft tabular-nums">
                      ({s.failed}/{s.referrals})
                    </span>
                  </span>
                </li>
              ))}
            </ul>
          </div>

          <div className="flex flex-col gap-3">
            <h3 className={h3}>{t("gaps_table_title")}</h3>
            <div className="overflow-x-auto">
              <table className="w-full min-w-[420px] border-collapse">
                <thead>
                  <tr className="border-b border-line">
                    <th scope="col" className={th}>{t("col_region")}</th>
                    <th scope="col" className={th}>{t("col_service")}</th>
                    <th scope="col" className={th}>{t("col_reason")}</th>
                    <th scope="col" className={`${th} text-right`}>{t("col_count")}</th>
                  </tr>
                </thead>
                <tbody>
                  {data.referral_gaps.map((g, i) => (
                    <tr key={i} className="border-b border-line last:border-0">
                      <td className={td}>{t(`region_${g.region}` as TextKey)}</td>
                      <td className={td}>{t(`type_${g.service_type}` as TextKey)}</td>
                      <td className={td}>{t(`reason_${g.reason}` as TextKey)}</td>
                      <td className={`${td} text-right font-semibold tabular-nums`}>{g.count}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>
        </div>
      </section>

      <section className={card}>
        <h2 className={h2}>{t("flags_title")}</h2>
        <ul className="flex flex-col divide-y divide-line">
          {data.legal_gap_flags.map((f) => (
            <li key={f.flag_id} className="flex flex-wrap items-start justify-between gap-x-6 gap-y-2 py-3.5">
              <div className="min-w-0 flex-1">
                <p className="text-ink">{f.note}</p>
                <p className="text-sm text-ink-soft tabular-nums">
                  {f.count} {t("flags_questions")}
                </p>
              </div>
              <span className="rounded border border-amber-200 bg-amber-50 px-2.5 py-0.5 text-sm font-semibold text-amber-800">
                {t("flags_needs_review")}
              </span>
            </li>
          ))}
        </ul>
      </section>

      <p className="flex items-center gap-2 text-sm text-ink-soft">
        <ShieldCheck size={18} aria-hidden="true" className="shrink-0 text-gold" />
        {t("insights_hidden").replace("{n}", String(data.min_group))}
      </p>
    </main>
  );
}
