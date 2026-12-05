import type { TextKey } from "@/i18n/LanguageProvider";

// VERIFY: every number must be confirmed by phone before the demo (PDR 11.3).
// Do not add a number here that is not in the PDR.
export const EMERGENCY_NUMBERS: { labelKey: TextKey; phone: string }[] = [
  { labelKey: "emergency_police", phone: "991" },
  { labelKey: "emergency_ewla", phone: "7711" },
];
