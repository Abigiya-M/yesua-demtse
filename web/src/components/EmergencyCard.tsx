"use client";

import { Phone } from "lucide-react";
import { useLanguage } from "@/i18n/LanguageProvider";
import { EMERGENCY_NUMBERS } from "@/content/emergency";

// Emergency numbers. On a high-danger screen this must be the first thing shown (PDR FR-03).
export default function EmergencyCard({ headingId = "emergency-heading" }: { headingId?: string }) {
  const { t } = useLanguage();

  return (
    <section
      aria-labelledby={headingId}
      className="flex flex-col gap-4 rounded-lg border-2 border-primary bg-[#fbece6] p-5"
    >
      <h2 id={headingId} className="font-headline text-2xl font-semibold leading-tight text-ink">
        {t("emergency_title")}
      </h2>
      <ul className="flex flex-col gap-3">
        {EMERGENCY_NUMBERS.map((n) => (
          <li key={n.phone}>
            <a
              href={`tel:${n.phone}`}
              className="flex min-h-16 items-center justify-between gap-4 rounded-md border border-line bg-surface-card px-4 transition-colors hover:border-primary"
            >
              <span className="flex items-center gap-3">
                <span className="flex h-10 w-10 items-center justify-center rounded-full bg-primary text-on-primary">
                  <Phone size={18} aria-hidden="true" />
                </span>
                <span className="text-lg font-semibold text-ink">{t(n.labelKey)}</span>
              </span>
              <span className="text-[1.75rem] font-bold tracking-wide text-primary">{n.phone}</span>
            </a>
          </li>
        ))}
      </ul>
    </section>
  );
}
