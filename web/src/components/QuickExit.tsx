"use client";

import { useEffect } from "react";
import { LogOut } from "lucide-react";
import { useLanguage } from "@/i18n/LanguageProvider";
import { deleteSession } from "@/api/client";
import { getSessionId } from "@/lib/session";

// A neutral page to land on. replace() means the Back button cannot return here.
const NEUTRAL_URL = "https://www.google.com/search?q=weather";

export function quickExit() {
  deleteSession(getSessionId()); // ask the backend to delete her chat now
  try {
    window.localStorage.clear();
    window.sessionStorage.clear();
  } catch {
    /* storage blocked: nothing to clear */
  }
  document.body.style.display = "none"; // hide at once, before the new page loads
  window.location.replace(NEUTRAL_URL);
}

// Quick exit (PDR FR-12): one tap, or press Escape twice.
export default function QuickExit() {
  const { t } = useLanguage();

  useEffect(() => {
    let last = 0;
    const handler = (e: KeyboardEvent) => {
      if (e.key !== "Escape") return;
      const now = Date.now();
      if (now - last < 1000) quickExit();
      last = now;
    };
    window.addEventListener("keydown", handler);
    return () => window.removeEventListener("keydown", handler);
  }, []);

  return (
    <button
      type="button"
      onClick={quickExit}
      aria-label={t("quick_exit_label")}
      className="inline-flex min-h-9 items-center gap-2 rounded-full bg-surface-card px-4 text-sm font-semibold text-ink shadow-sm transition-colors hover:bg-rose"
    >
      <LogOut size={16} aria-hidden="true" />
      {t("quick_exit")}
    </button>
  );
}
