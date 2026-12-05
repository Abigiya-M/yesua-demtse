"use client";

import { useState } from "react";
import { Send } from "lucide-react";
import { useLanguage, type TextKey } from "@/i18n/LanguageProvider";
import { useSettings } from "@/lib/settings";

export default function Composer({ onSend, disabled }: { onSend: (text: string) => void; disabled: boolean }) {
  const { t } = useLanguage();
  const { retentionHours } = useSettings();
  const [text, setText] = useState("");

  const submit = () => {
    const value = text.trim();
    if (!value || disabled) return;
    onSend(value);
    setText("");
  };

  return (
    <div className="sticky bottom-0 border-t border-line bg-surface">
      <div className="mx-auto flex max-w-xl flex-col gap-2 px-4 py-3">
        <form
          onSubmit={(e) => {
            e.preventDefault();
            submit();
          }}
          className="flex items-end gap-2"
        >
          <label htmlFor="chat-input" className="sr-only">
            {t("chat_placeholder")}
          </label>
          <textarea
            id="chat-input"
            rows={2}
            value={text}
            onChange={(e) => setText(e.target.value)}
            onKeyDown={(e) => {
              if (e.key === "Enter" && !e.shiftKey && !e.nativeEvent.isComposing) {
                e.preventDefault();
                submit();
              }
            }}
            placeholder={t("chat_placeholder")}
            autoComplete="off"
            className="min-h-14 flex-1 resize-none rounded-md border border-outline bg-surface-card px-3 py-2.5 text-ink placeholder:text-ink-soft"
          />
          <button
            type="submit"
            disabled={disabled || text.trim() === ""}
            className="inline-flex min-h-14 items-center gap-2 rounded bg-primary px-4 text-base font-semibold text-on-primary transition-colors hover:bg-primary-hover disabled:opacity-50"
          >
            {t("chat_send")}
            <Send size={18} aria-hidden="true" />
          </button>
        </form>
        <p className="text-sm text-ink-soft">{t("chat_retention").replace("{time}", t(`retention_${retentionHours}` as TextKey))}</p>
      </div>
    </div>
  );
}
