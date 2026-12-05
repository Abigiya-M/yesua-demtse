"use client";

import Link from "next/link";
import { useEffect, useRef, useState } from "react";
import { ArrowLeft, Check, Info, Trash2 } from "lucide-react";
import { useLanguage, type TextKey } from "@/i18n/LanguageProvider";
import { deleteSession } from "@/api/client";
import { clearMemory, getSessionId } from "@/lib/session";
import { RETENTION_OPTIONS, resetSettings, updateSettings, useSettings } from "@/lib/settings";
import PageHeader from "@/components/PageHeader";
import LanguageSwitch from "@/components/LanguageSwitch";

const STORED: TextKey[] = ["settings_store_1", "settings_store_2", "settings_store_3", "settings_store_4"];

// Settings (PDR 12.1): auto-delete time, disguised mode, delete everything now.
export default function SettingsPage() {
  const { t } = useLanguage();
  const settings = useSettings();
  const [confirming, setConfirming] = useState(false);
  const [deleted, setDeleted] = useState(false);
  const cancelRef = useRef<HTMLButtonElement>(null);

  useEffect(() => {
    if (confirming) cancelRef.current?.focus();
  }, [confirming]);

  function deleteEverything() {
    deleteSession(getSessionId()); // backend deletes the session and its messages now
    clearMemory();
    try {
      window.localStorage.clear();
      window.sessionStorage.clear();
    } catch {
      /* storage blocked: nothing was stored */
    }
    resetSettings();
    setConfirming(false);
    setDeleted(true);
  }

  const card = "flex flex-col gap-4 rounded-lg border border-line bg-surface-card p-5";
  const heading = "font-headline text-2xl font-semibold leading-tight text-ink";

  return (
    <>
      <PageHeader />
      <main className="mx-auto flex max-w-xl flex-col gap-5 px-4 pb-16 pt-8">
        <h1 className="font-headline text-[2.5rem] font-semibold leading-[1.1] text-ink">{t("settings_title")}</h1>

        <section className={card}>
          <h2 id="retention-heading" className={heading}>
            {t("settings_retention")}
          </h2>
          <div role="radiogroup" aria-labelledby="retention-heading" className="grid grid-cols-2 gap-2">
            {RETENTION_OPTIONS.map((hours) => {
              const selected = settings.retentionHours === hours;
              return (
                <button
                  key={hours}
                  type="button"
                  role="radio"
                  aria-checked={selected}
                  onClick={() => updateSettings({ retentionHours: hours })}
                  className={`flex min-h-14 items-center justify-center gap-2 rounded-md border px-3 font-semibold transition-colors ${
                    selected
                      ? "border-primary bg-primary text-on-primary"
                      : "border-outline bg-surface text-ink hover:border-primary"
                  }`}
                >
                  {selected && <Check size={20} aria-hidden="true" />}
                  {t(`retention_${hours}` as TextKey)}
                </button>
              );
            })}
          </div>
        </section>

        <section className={card}>
          <div className="flex items-center justify-between gap-4">
            <h2 id="disguise-heading" className={heading}>
              {t("settings_disguise")}
            </h2>
            <button
              type="button"
              role="switch"
              aria-checked={settings.disguised}
              aria-labelledby="disguise-heading"
              onClick={() => updateSettings({ disguised: !settings.disguised })}
              className={`relative h-8 w-14 shrink-0 rounded-full border-2 transition-colors ${
                settings.disguised ? "border-primary bg-primary" : "border-outline bg-cream"
              }`}
            >
              <span
                className={`absolute top-0.5 h-6 w-6 rounded-full bg-surface-card shadow transition-[left] ${
                  settings.disguised ? "left-[1.6rem]" : "left-0.5"
                }`}
              />
            </button>
          </div>
          <p className="text-ink-soft">{t("settings_disguise_text")}</p>
        </section>

        <section className={card}>
          <h2 className={heading}>{t("settings_language")}</h2>
          <div>
            <LanguageSwitch />
          </div>
        </section>

        <section className={card}>
          <p className="text-ink-soft">{t("settings_delete_text")}</p>
          <button
            type="button"
            onClick={() => {
              setDeleted(false);
              setConfirming(true);
            }}
            className="flex min-h-14 items-center justify-center gap-2 rounded border-2 border-primary bg-surface-card px-6 font-semibold text-primary transition-colors hover:bg-[#fbece6]"
          >
            <Trash2 size={20} aria-hidden="true" />
            {t("settings_delete")}
          </button>
          {deleted && (
            <p role="status" className="flex items-center gap-2 font-semibold text-[#2e5a44]">
              <Check size={20} aria-hidden="true" />
              {t("settings_deleted")}
            </p>
          )}
        </section>

        <section className={`${card} bg-surface-low`}>
          <h2 className={heading}>{t("settings_store")}</h2>
          <ul className="flex list-disc flex-col gap-1.5 pl-5 text-ink">
            {STORED.map((k) => (
              <li key={k}>{t(k)}</li>
            ))}
          </ul>
          <p className="flex items-start gap-3 border-t border-line pt-4 text-ink">
            <Info size={20} aria-hidden="true" className="mt-1 shrink-0 text-gold" />
            <span>{t("settings_store_note")}</span>
          </p>
        </section>

        <Link
          href="/"
          className="inline-flex min-h-11 items-center gap-2 self-start text-[15px] font-semibold text-primary underline-offset-4 hover:underline"
        >
          <ArrowLeft size={20} aria-hidden="true" />
          {t("back")}
        </Link>
      </main>

      {confirming && (
        <div
          className="fixed inset-0 z-[60] flex items-center justify-center bg-ink/60 p-4"
          onClick={(e) => e.target === e.currentTarget && setConfirming(false)}
          onKeyDown={(e) => e.key === "Escape" && setConfirming(false)}
        >
          <div
            role="alertdialog"
            aria-modal="true"
            aria-labelledby="delete-title"
            aria-describedby="delete-text"
            className="flex w-full max-w-sm flex-col gap-4 rounded-lg border border-line bg-surface-card p-6 shadow-xl"
          >
            <h2 id="delete-title" className={heading}>
              {t("settings_delete_confirm_title")}
            </h2>
            <p id="delete-text" className="text-ink-soft">
              {t("settings_delete_confirm_text")}
            </p>
            <div className="flex flex-col gap-3">
              <button
                type="button"
                onClick={deleteEverything}
                className="min-h-14 rounded bg-primary px-6 font-semibold text-on-primary transition-colors hover:bg-primary-hover"
              >
                {t("settings_delete_yes")}
              </button>
              <button
                ref={cancelRef}
                type="button"
                onClick={() => setConfirming(false)}
                className="min-h-14 rounded border border-outline bg-surface-card px-6 font-semibold text-ink transition-colors hover:border-primary"
              >
                {t("cancel")}
              </button>
            </div>
          </div>
        </div>
      )}
    </>
  );
}
