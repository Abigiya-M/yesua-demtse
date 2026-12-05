"use client";

import { useState } from "react";
import { useLanguage, type TextKey } from "@/i18n/LanguageProvider";
import { USE_MOCKS } from "@/api/client";
import ServiceAdmin from "@/components/staff/ServiceAdmin";
import LawAdmin from "@/components/staff/LawAdmin";

const TABS: { id: "services" | "laws"; label: TextKey }[] = [
  { id: "services", label: "admin_tab_services" },
  { id: "laws", label: "admin_tab_laws" },
];

// Admin (PDR 12.2): the service directory and the law library.
// TODO: admin role only, once staff login and roles exist on the backend.
export default function AdminPage() {
  const { t } = useLanguage();
  const [tab, setTab] = useState<"services" | "laws">("services");

  return (
    <main className="flex flex-col gap-6">
      <div className="flex flex-col gap-1">
        <h1 className="font-headline text-[2.25rem] font-semibold leading-tight text-ink">{t("admin_title")}</h1>
        <p className="max-w-3xl text-ink-soft">{t("admin_intro")}</p>
        {USE_MOCKS && <p className="text-sm text-ink-soft">{t("admin_sample")}</p>}
      </div>

      <div role="tablist" aria-label={t("admin_title")} className="flex gap-1 border-b border-line">
        {TABS.map((x) => (
          <button
            key={x.id}
            type="button"
            role="tab"
            id={`tab-${x.id}`}
            aria-selected={tab === x.id}
            aria-controls={`panel-${x.id}`}
            onClick={() => setTab(x.id)}
            className={`-mb-px border-b-2 px-4 py-2.5 text-[15px] font-semibold transition-colors ${
              tab === x.id ? "border-primary text-primary" : "border-transparent text-ink-soft hover:text-ink"
            }`}
          >
            {t(x.label)}
          </button>
        ))}
      </div>

      <div role="tabpanel" id={`panel-${tab}`} aria-labelledby={`tab-${tab}`}>
        {tab === "services" ? <ServiceAdmin /> : <LawAdmin />}
      </div>
    </main>
  );
}
