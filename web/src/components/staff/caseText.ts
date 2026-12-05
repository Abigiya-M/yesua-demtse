import type { TextKey } from "@/i18n/LanguageProvider";
import type { CaseStatus, DangerLevel } from "@/api/client";

// Shared labels and colours for the responder pages.
export const LEVEL_LABEL: Record<DangerLevel, TextKey> = {
  high: "level_high",
  medium: "level_medium",
  low: "level_low",
};
export const LEVEL_STYLE: Record<DangerLevel, string> = {
  high: "border-red-200 bg-red-50 text-red-800",
  medium: "border-amber-200 bg-amber-50 text-amber-800",
  low: "border-emerald-200 bg-emerald-50 text-emerald-800",
};
export const LEVEL_ORDER: Record<DangerLevel, number> = { high: 0, medium: 1, low: 2 };

export const STATUS_LABEL: Record<CaseStatus, TextKey> = {
  waiting: "case_waiting",
  accepted: "case_accepted",
  referred: "case_referred",
  declined: "case_declined",
};
export const STATUS_STYLE: Record<CaseStatus, string> = {
  waiting: "border-line bg-surface-low text-ink",
  accepted: "border-blue-200 bg-blue-50 text-blue-800",
  referred: "border-purple-200 bg-purple-50 text-purple-800",
  declined: "border-slate-200 bg-slate-100 text-slate-700",
};

export const minutesSince = (iso: string, now: number) => Math.max(0, Math.floor((now - new Date(iso).getTime()) / 60000));

export function formatWait(minutes: number, h: string, m: string) {
  const hours = Math.floor(minutes / 60);
  return hours > 0 ? `${hours}${h} ${minutes % 60}${m}` : `${minutes}${m}`;
}
