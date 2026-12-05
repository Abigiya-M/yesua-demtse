"use client";

import { useLanguage, type Lang } from "@/i18n/LanguageProvider";

const OPTIONS: { code: Lang; label: string }[] = [
  { code: "en", label: "English" },
  { code: "am", label: "አማርኛ" },
];

export default function LanguageSwitch({ tone = "light" }: { tone?: "light" | "dark" }) {
  const { lang, setLang, t } = useLanguage();
  const frame =
    tone === "dark" ? "border-ink-soft bg-ink" : "border-line bg-surface-low";
  const idle =
    tone === "dark" ? "text-cream hover:text-on-primary" : "text-ink-soft hover:text-primary";

  return (
    <div
      role="group"
      aria-label={t("language_label")}
      className={`inline-flex items-center rounded-full border p-0.5 ${frame}`}
    >
      {OPTIONS.map((o) => (
        <button
          key={o.code}
          type="button"
          lang={o.code}
          aria-pressed={lang === o.code}
          onClick={() => setLang(o.code)}
          className={`min-h-9 rounded-full px-3.5 text-sm font-medium transition-colors ${
            lang === o.code ? "bg-primary text-on-primary" : idle
          }`}
        >
          {o.label}
        </button>
      ))}
    </div>
  );
}
