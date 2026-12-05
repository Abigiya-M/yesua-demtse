"use client";

import Link from "next/link";
import { ArrowLeft, House, MessageCircle } from "lucide-react";
import { useLanguage } from "@/i18n/LanguageProvider";
import PageHeader from "@/components/PageHeader";
import EmergencyCard from "@/components/EmergencyCard";
import SafetyCheck from "@/components/SafetyCheck";

// Get help now (PDR 12.1): emergency numbers first, then a short safety check.
export default function GetHelpNowPage() {
  const { t } = useLanguage();

  return (
    <>
      <PageHeader />
      <main className="mx-auto flex max-w-xl flex-col gap-6 px-4 pb-16 pt-8">
        <div className="flex flex-col gap-2">
          <h1 className="font-headline text-[2.5rem] font-semibold leading-[1.1] text-ink">
            {t("help_page_title")}
          </h1>
          <p className="text-lg text-ink-soft">{t("help_page_subtitle")}</p>
        </div>

        <EmergencyCard />
        <SafetyCheck />

        <div className="flex flex-col gap-3">
          <Link
            href="/shelter"
            className="inline-flex min-h-14 items-center justify-center gap-2 rounded bg-primary px-6 text-base font-semibold text-on-primary transition-colors hover:bg-primary-hover"
          >
            <House size={20} aria-hidden="true" />
            {t("find_shelter")}
          </Link>
          <Link
            href="/chat"
            className="inline-flex min-h-14 items-center justify-center gap-2 rounded border border-outline bg-surface-card px-6 text-base font-semibold text-ink transition-colors hover:border-primary hover:text-primary"
          >
            <MessageCircle size={20} aria-hidden="true" />
            {t("talk_to_us")}
          </Link>
          <Link
            href="/"
            className="inline-flex min-h-11 items-center gap-2 self-start pt-2 text-[15px] font-semibold text-primary underline-offset-4 hover:underline"
          >
            <ArrowLeft size={18} aria-hidden="true" />
            {t("back")}
          </Link>
        </div>
      </main>
    </>
  );
}
