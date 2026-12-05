"use client";

import { Phone } from "lucide-react";
import { useLanguage } from "@/i18n/LanguageProvider";
import { EMERGENCY_NUMBERS } from "@/content/emergency";
import QuickExit from "./QuickExit";

// Always on screen: emergency numbers on the left, Quick exit on the right.
export default function SafetyBar() {
  const { t } = useLanguage();

  return (
    <div className="fixed inset-x-0 top-0 z-50 bg-ink text-cream">
      <div className="mx-auto flex h-12 max-w-[88rem] items-center justify-between gap-3 px-4 sm:px-6 lg:px-10">
        <p className="flex min-w-0 items-center gap-x-2 text-[13px] font-medium tracking-wide">
          <Phone size={16} aria-hidden="true" className="shrink-0 text-gold-light" />
          <span className="hidden sm:inline">{t("emergency_label")}</span>
          {EMERGENCY_NUMBERS.map((n, i) => (
            <span key={n.phone} className="flex items-center gap-x-2">
              {i > 0 && <span aria-hidden="true">·</span>}
              <a
                href={`tel:${n.phone}`}
                className="whitespace-nowrap text-on-primary underline-offset-4 hover:underline"
              >
                {t(n.labelKey)} {n.phone}
              </a>
            </span>
          ))}
        </p>
        <QuickExit />
      </div>
    </div>
  );
}
