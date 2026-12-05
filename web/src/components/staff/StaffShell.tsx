"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { Info } from "lucide-react";
import { useLanguage, type TextKey } from "@/i18n/LanguageProvider";
import { USE_MOCKS } from "@/api/client";
import LanguageSwitch from "@/components/LanguageSwitch";
import Logo from "@/components/landing/Logo";

const NAV: { href: string; label: TextKey }[] = [
  { href: "/staff/cases", label: "staff_nav_cases" },
  { href: "/staff/dashboard", label: "staff_nav_dashboard" },
  { href: "/staff/audit", label: "staff_nav_audit" },
  { href: "/staff/admin", label: "staff_nav_admin" },
];

// Frame for every responder page: top bar, navigation and the demo-data notice.
// TODO: require a responder login before showing anything here (PDR NFR-06).
export default function StaffShell({ children }: { children: React.ReactNode }) {
  const { t } = useLanguage();
  const pathname = usePathname();

  return (
    <div className="min-h-dvh bg-surface">
      <header className="border-b border-line bg-surface-card">
        <div className="mx-auto flex max-w-6xl flex-wrap items-center justify-between gap-x-6 gap-y-2 px-4 py-3 lg:px-8">
          <div className="flex items-center gap-2.5 text-ink">
            <Logo size={24} className="text-primary" />
            <span className="font-headline text-xl font-semibold tracking-wide">{t("brand")}</span>
            <span className="hidden border-l border-line pl-2.5 text-sm text-ink-soft sm:inline">{t("staff_portal")}</span>
          </div>
          <LanguageSwitch />
          <nav aria-label={t("staff_portal")} className="order-last flex w-full gap-1 overflow-x-auto lg:order-none lg:w-auto">
            {NAV.map((n) => {
              const active = pathname.startsWith(n.href);
              return (
                <Link
                  key={n.href}
                  href={n.href}
                  aria-current={active ? "page" : undefined}
                  className={`whitespace-nowrap rounded px-3 py-2 text-[15px] font-semibold transition-colors ${
                    active ? "bg-ink text-surface" : "text-ink hover:bg-cream"
                  }`}
                >
                  {t(n.label)}
                </Link>
              );
            })}
          </nav>
        </div>
      </header>

      <div className="mx-auto flex max-w-6xl flex-col gap-6 px-4 py-6 lg:px-8">
        {USE_MOCKS && (
          <p role="status" className="flex items-start gap-3 rounded-lg border border-gold-light bg-[#f6eedb] p-3.5 text-[15px] text-ink">
            <Info size={20} aria-hidden="true" className="mt-0.5 shrink-0 text-gold" />
            <span>{t("staff_synthetic")}</span>
          </p>
        )}
        {children}
      </div>
    </div>
  );
}
