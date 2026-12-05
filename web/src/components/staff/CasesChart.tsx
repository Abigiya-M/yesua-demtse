"use client";

import { useState } from "react";
import { useLanguage, type TextKey } from "@/i18n/LanguageProvider";
import type { InsightCaseType, InsightRegion, Insights } from "@/api/client";

// Fixed colour per type of violence: the colour follows the type, never its rank.
// Checked for colour-blind separation on the card surface. Two of the four are lighter
// than 3:1 against the card, so the chart always ships with a legend, a readout and a table.
const TYPES: { type: InsightCaseType; label: TextKey; color: string }[] = [
  { type: "domestic_violence", label: "consent_case_domestic", color: "#963426" },
  { type: "sextortion", label: "consent_case_sextortion", color: "#257de0" },
  { type: "sexual_violence", label: "consent_case_sexual", color: "#00a888" },
  { type: "other", label: "consent_case_other", color: "#d28e05" },
];
const REGIONS: InsightRegion[] = ["addis_ababa", "oromia", "amhara", "sidama", "tigray"];

// Stacked horizontal bars: cases by region and type of violence.
// Rows arrive already filtered for the minimum group size, so a hidden group has no bar.
export default function CasesChart({ rows }: { rows: Insights["by_region_type"] }) {
  const { t } = useLanguage();
  const [focus, setFocus] = useState<string | null>(null);

  const usedTypes = TYPES.filter((ty) => rows.some((r) => r.case_type === ty.type));
  const data = REGIONS.map((region) => {
    const parts = usedTypes
      .map((ty) => ({ ...ty, count: rows.find((r) => r.region === region && r.case_type === ty.type)?.count ?? 0 }))
      .filter((p) => p.count > 0);
    return { region, parts, total: parts.reduce((sum, p) => sum + p.count, 0) };
  }).filter((d) => d.total > 0);
  const max = Math.max(1, ...data.map((d) => d.total));
  const regionName = (r: InsightRegion) => t(`region_${r}` as TextKey);

  return (
    <div className="flex flex-col gap-4">
      <ul className="flex flex-wrap gap-x-5 gap-y-1.5 text-sm text-ink">
        {usedTypes.map((ty) => (
          <li key={ty.type} className="flex items-center gap-2">
            <span aria-hidden="true" className="h-3 w-3 rounded-sm" style={{ background: ty.color }} />
            {t(ty.label)}
          </li>
        ))}
      </ul>

      <div className="flex flex-col gap-3" onMouseLeave={() => setFocus(null)}>
        {data.map((d) => (
          <div key={d.region} className="grid grid-cols-[6.5rem_1fr_3rem] items-center gap-3">
            <span className="text-sm text-ink">{regionName(d.region)}</span>
            <div className="flex h-7 gap-0.5" style={{ width: `${(d.total / max) * 100}%` }}>
              {d.parts.map((p, i) => {
                const text = `${regionName(d.region)} · ${t(p.label)}: ${p.count}`;
                return (
                  <button
                    key={p.type}
                    type="button"
                    aria-label={text}
                    onMouseEnter={() => setFocus(text)}
                    onFocus={() => setFocus(text)}
                    onClick={() => setFocus(text)}
                    className={`h-full min-w-1 transition-opacity hover:opacity-80 ${i === d.parts.length - 1 ? "rounded-r" : ""}`}
                    style={{ background: p.color, flexGrow: p.count, flexBasis: 0 }}
                  />
                );
              })}
            </div>
            <span className="text-right text-sm font-semibold text-ink tabular-nums">{d.total}</span>
          </div>
        ))}
      </div>

      <p aria-live="polite" className="min-h-6 text-sm text-ink-soft">
        {focus ?? t("chart_hint")}
      </p>

      <details className="text-sm">
        <summary className="cursor-pointer font-semibold text-primary">{t("chart_table")}</summary>
        <div className="mt-3 overflow-x-auto">
          <table className="w-full min-w-[480px] border-collapse text-left">
            <thead>
              <tr className="border-b border-line">
                <th scope="col" className="py-2 pr-3 font-semibold text-ink-soft">{t("col_region")}</th>
                {usedTypes.map((ty) => (
                  <th key={ty.type} scope="col" className="py-2 pr-3 text-right font-semibold text-ink-soft">{t(ty.label)}</th>
                ))}
                <th scope="col" className="py-2 text-right font-semibold text-ink-soft">{t("chart_total")}</th>
              </tr>
            </thead>
            <tbody>
              {data.map((d) => (
                <tr key={d.region} className="border-b border-line last:border-0">
                  <th scope="row" className="py-2 pr-3 font-normal text-ink">{regionName(d.region)}</th>
                  {usedTypes.map((ty) => (
                    <td key={ty.type} className="py-2 pr-3 text-right text-ink tabular-nums">
                      {d.parts.find((p) => p.type === ty.type)?.count ?? "–"}
                    </td>
                  ))}
                  <td className="py-2 text-right font-semibold text-ink tabular-nums">{d.total}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </details>
    </div>
  );
}
