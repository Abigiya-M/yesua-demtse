"use client";

import { useRouter } from "next/navigation";
import { useState } from "react";
import { Info } from "lucide-react";
import { useLanguage } from "@/i18n/LanguageProvider";
import { USE_MOCKS, staffLogin } from "@/api/client";
import { setStaffSession } from "@/lib/staffAuth";
import LanguageSwitch from "@/components/LanguageSwitch";
import Logo from "@/components/landing/Logo";

// Responder sign in (PDR 12.2). The password is sent once to the backend and never stored here.
export default function StaffLoginPage() {
  const { t } = useLanguage();
  const router = useRouter();
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [state, setState] = useState<"idle" | "busy" | "required" | "error">("idle");

  async function submit(e: React.FormEvent) {
    e.preventDefault();
    if (email.trim() === "" || password === "") return setState("required");
    setState("busy");
    try {
      setStaffSession(await staffLogin(email.trim(), password));
      router.replace("/staff/cases");
    } catch {
      setPassword("");
      setState("error");
    }
  }

  const input = "min-h-12 rounded-md border border-outline bg-surface px-3 font-normal text-ink";
  const label = "flex flex-col gap-1.5 text-sm font-semibold text-ink";

  return (
    <main className="mx-auto flex min-h-dvh max-w-sm flex-col justify-center gap-6 px-4 py-10">
      <div className="flex items-center justify-between gap-3">
        <div className="flex items-center gap-2.5 text-ink">
          <Logo size={28} className="text-primary" />
          <span className="font-headline text-2xl font-semibold tracking-wide">{t("brand")}</span>
        </div>
        <LanguageSwitch />
      </div>

      <form onSubmit={submit} noValidate className="flex flex-col gap-5 rounded-lg border border-line bg-surface-card p-6 shadow-[0_12px_32px_-8px_rgba(48,35,31,0.12)]">
        <h1 className="font-headline text-[2rem] font-semibold leading-tight text-ink">{t("login_title")}</h1>
        <label className={label}>
          {t("login_email")}
          <input type="email" autoComplete="username" value={email} onChange={(e) => { setEmail(e.target.value); setState("idle"); }} className={input} />
        </label>
        <label className={label}>
          {t("login_password")}
          <input type="password" autoComplete="current-password" value={password} onChange={(e) => { setPassword(e.target.value); setState("idle"); }} className={input} />
        </label>
        <p role="alert" className="min-h-6 text-[15px] font-semibold text-primary">
          {state === "required" ? t("login_required") : state === "error" ? t("login_error") : ""}
        </p>
        <button
          type="submit"
          disabled={state === "busy"}
          className="min-h-14 rounded bg-primary px-6 text-base font-semibold text-on-primary transition-colors hover:bg-primary-hover disabled:opacity-50"
        >
          {state === "busy" ? t("login_signing_in") : t("login_submit")}
        </button>
        <p className="text-sm text-ink-soft">{t("login_note")}</p>
      </form>

      {USE_MOCKS && (
        <p className="flex items-start gap-3 rounded-lg border border-gold-light bg-[#f6eedb] p-3.5 text-[15px] text-ink">
          <Info size={20} aria-hidden="true" className="mt-0.5 shrink-0 text-gold" />
          <span>{t("login_demo")}</span>
        </p>
      )}
    </main>
  );
}
