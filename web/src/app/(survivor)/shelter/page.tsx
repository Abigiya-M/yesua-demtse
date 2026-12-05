"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { ArrowLeft, Info } from "lucide-react";
import { useLanguage, type TextKey } from "@/i18n/LanguageProvider";
import { getServices, type Service, type ServiceType, type Town } from "@/api/client";
import PageHeader from "@/components/PageHeader";
import ShelterCard from "@/components/ShelterCard";

// Demo scope is Addis Ababa and Adama (PDR 2.4).
const TOWNS: Town[] = ["addis_ababa", "adama"];
const TYPES: ServiceType[] = ["shelter", "one_stop_center", "police_gender_desk", "health_facility", "hotline"];

// Find shelter (PDR 12.1, FR-07). The chosen town is not saved anywhere.
export default function FindShelterPage() {
  const { t, lang } = useLanguage();
  const [services, setServices] = useState<Service[] | null>(null);
  const [failed, setFailed] = useState(false);
  const [town, setTown] = useState<Town | "all">("all");
  const [type, setType] = useState<ServiceType | "all">("all");

  useEffect(() => {
    let active = true;
    setFailed(false);
    getServices(lang)
      .then((list) => active && setServices(list))
      .catch(() => active && setFailed(true));
    return () => {
      active = false;
    };
  }, [lang]);

  const shown = (services ?? []).filter(
    (s) => (town === "all" || s.town === town) && (type === "all" || s.type === type),
  );
  const hasSamples = (services ?? []).some((s) => s.sample);

  const chip = (active: boolean) =>
    `min-h-11 rounded-md border px-3.5 text-[15px] font-semibold transition-colors ${
      active ? "border-ink bg-ink text-surface" : "border-line bg-surface-card text-ink hover:border-primary"
    }`;

  return (
    <>
      <PageHeader />
      <main className="mx-auto flex max-w-xl flex-col gap-6 px-4 pb-16 pt-8">
        <div className="flex flex-col gap-2">
          <h1 className="font-headline text-[2.5rem] font-semibold leading-[1.1] text-ink">{t("shelter_title")}</h1>
          <p className="text-lg text-ink-soft">{t("shelter_intro")}</p>
        </div>

        <section aria-label={t("type_label")} className="flex flex-col gap-4">
          <div className="flex flex-col gap-1.5">
            <label htmlFor="town-filter" className="text-sm font-semibold text-ink">
              {t("town_label")}
            </label>
            <select
              id="town-filter"
              value={town}
              onChange={(e) => setTown(e.target.value as Town | "all")}
              className="min-h-14 rounded-md border border-outline bg-surface-card px-3 text-ink"
            >
              <option value="all">{t("town_all")}</option>
              {TOWNS.map((x) => (
                <option key={x} value={x}>
                  {t(`town_${x}` as TextKey)}
                </option>
              ))}
            </select>
          </div>

          <div role="group" aria-label={t("type_label")} className="flex flex-wrap gap-2">
            <button type="button" aria-pressed={type === "all"} onClick={() => setType("all")} className={chip(type === "all")}>
              {t("type_all")}
            </button>
            {TYPES.map((x) => (
              <button key={x} type="button" aria-pressed={type === x} onClick={() => setType(x)} className={chip(type === x)}>
                {t(`type_${x}` as TextKey)}
              </button>
            ))}
          </div>
        </section>

        {hasSamples && (
          <p className="flex items-start gap-3 rounded-lg border border-gold-light bg-[#f6eedb] p-4 text-ink">
            <Info size={20} aria-hidden="true" className="mt-1 shrink-0 text-gold" />
            <span>{t("shelter_sample")}</span>
          </p>
        )}

        <section aria-live="polite" className="flex flex-col gap-4">
          {failed ? (
            <p role="alert" className="rounded-lg border border-primary bg-[#fbece6] p-4 text-ink">
              {t("shelter_error")}
            </p>
          ) : services === null ? (
            <p className="text-ink-soft">{t("loading")}</p>
          ) : shown.length === 0 ? (
            <p className="rounded-lg border border-line bg-surface-low p-4 text-ink">{t("shelter_empty")}</p>
          ) : (
            shown.map((s) => <ShelterCard key={`${s.entry_id}-${lang}`} service={s} />)
          )}
        </section>

        <Link
          href="/"
          className="inline-flex min-h-11 items-center gap-2 self-start text-[15px] font-semibold text-primary underline-offset-4 hover:underline"
        >
          <ArrowLeft size={20} aria-hidden="true" />
          {t("back")}
        </Link>
      </main>
    </>
  );
}
