"use client";

import { useLanguage, type TextKey } from "@/i18n/LanguageProvider";
import type { ConsentField, SharedFields } from "@/api/client";

type FieldConfig = {
  field: ConsentField;
  label: TextKey;
  hint?: TextKey;
  // Choices keep free text (and so names or other personal details) to a minimum.
  options?: { value: string; label: TextKey }[];
};

export const CONSENT_FIELDS: FieldConfig[] = [
  {
    field: "case_type",
    label: "consent_case",
    options: [
      { value: "sexual_violence", label: "consent_case_sexual" },
      { value: "domestic_violence", label: "consent_case_domestic" },
      { value: "sextortion", label: "consent_case_sextortion" },
      { value: "other", label: "consent_case_other" },
    ],
  },
  {
    field: "region",
    label: "consent_region",
    options: [
      { value: "addis_ababa", label: "town_addis_ababa" },
      { value: "adama", label: "town_adama" },
      { value: "other", label: "consent_region_other" },
    ],
  },
  {
    field: "urgency",
    label: "consent_urgency",
    options: [
      { value: "today", label: "consent_urgency_today" },
      { value: "this_week", label: "consent_urgency_week" },
      { value: "not_urgent", label: "consent_urgency_later" },
    ],
  },
  { field: "contact_method", label: "consent_contact", hint: "consent_contact_hint" },
  {
    field: "help_wanted",
    label: "consent_help",
    options: [
      { value: "legal_advice", label: "consent_help_advice" },
      { value: "help_reporting", label: "consent_help_report" },
      { value: "protection_info", label: "consent_help_protection" },
      { value: "other", label: "consent_help_other" },
    ],
  },
];

export type ConsentState = Record<ConsentField, { value: string; ticked: boolean }>;

export const emptyConsent = (): ConsentState =>
  Object.fromEntries(CONSENT_FIELDS.map((f) => [f.field, { value: "", ticked: false }])) as ConsentState;

// Only lines that are ticked AND filled in are ever sent (PDR FR-09).
export function approvedFields(state: ConsentState): SharedFields {
  const out: SharedFields = {};
  for (const f of CONSENT_FIELDS) {
    const { value, ticked } = state[f.field];
    if (ticked && value.trim() !== "") out[f.field] = value.trim();
  }
  return out;
}

// Turns a stored value back into words in the current language.
export function useFieldText() {
  const { t } = useLanguage();
  return (field: ConsentField, value: string) => {
    const option = CONSENT_FIELDS.find((f) => f.field === field)?.options?.find((o) => o.value === value);
    return option ? t(option.label) : value;
  };
}

export default function ConsentList({
  state,
  onChange,
}: {
  state: ConsentState;
  onChange: (next: ConsentState) => void;
}) {
  const { t } = useLanguage();
  const control = "min-h-12 w-full rounded-md border border-outline bg-surface px-3 text-ink";

  const setValue = (field: ConsentField, value: string) =>
    // Filling a line in ticks it; clearing it unticks it. She can still untick by hand.
    onChange({ ...state, [field]: { value, ticked: value.trim() !== "" } });
  const setTicked = (field: ConsentField, ticked: boolean) =>
    onChange({ ...state, [field]: { ...state[field], ticked } });

  return (
    <ul className="flex flex-col gap-3">
      {CONSENT_FIELDS.map((f) => {
        const { value, ticked } = state[f.field];
        const inputId = `consent-${f.field}`;
        return (
          <li
            key={f.field}
            className={`flex gap-3 rounded-lg border bg-surface-card p-4 transition-colors ${
              ticked && value ? "border-primary" : "border-line"
            }`}
          >
            <input
              type="checkbox"
              checked={ticked && value.trim() !== ""}
              disabled={value.trim() === ""}
              onChange={(e) => setTicked(f.field, e.target.checked)}
              aria-label={`${t("consent_share_this")}: ${t(f.label)}`}
              className="mt-1 h-6 w-6 shrink-0 accent-primary"
            />
            <div className="flex min-w-0 flex-1 flex-col gap-1.5">
              <label htmlFor={inputId} className="font-semibold text-ink">
                {t(f.label)}
              </label>
              {f.options ? (
                <select id={inputId} value={value} onChange={(e) => setValue(f.field, e.target.value)} className={control}>
                  <option value="">{t("consent_choose")}</option>
                  {f.options.map((o) => (
                    <option key={o.value} value={o.value}>
                      {t(o.label)}
                    </option>
                  ))}
                </select>
              ) : (
                <input
                  id={inputId}
                  type="text"
                  value={value}
                  maxLength={120}
                  autoComplete="off"
                  onChange={(e) => setValue(f.field, e.target.value)}
                  aria-describedby={f.hint ? `${inputId}-hint` : undefined}
                  className={control}
                />
              )}
              {f.hint && (
                <p id={`${inputId}-hint`} className="text-sm text-ink-soft">
                  {t(f.hint)}
                </p>
              )}
            </div>
          </li>
        );
      })}
    </ul>
  );
}
