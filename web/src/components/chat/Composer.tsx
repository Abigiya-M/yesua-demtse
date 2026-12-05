"use client";

import { useRef, useState } from "react";
import { SendHorizontal } from "lucide-react";
import { useLanguage, type TextKey } from "@/i18n/LanguageProvider";
import { useSettings } from "@/lib/settings";

// Message box in the style of a chat app: a rounded field that grows with the text and a round send button.
export default function Composer({ onSend, disabled }: { onSend: (text: string) => void; disabled: boolean }) {
  const { t } = useLanguage();
  const { retentionHours } = useSettings();
  const [text, setText] = useState("");
  const field = useRef<HTMLTextAreaElement>(null);

  const resize = () => {
    const el = field.current;
    if (!el) return;
    el.style.height = "auto";
    el.style.height = `${Math.min(el.scrollHeight, 140)}px`;
  };

  const submit = () => {
    const value = text.trim();
    if (!value || disabled) return;
    onSend(value);
    setText("");
    requestAnimationFrame(resize);
  };

  const canSend = !disabled && text.trim() !== "";

  return (
    <div className="sticky bottom-0 border-t border-line bg-surface/95 backdrop-blur-md">
      <div className="mx-auto flex max-w-2xl flex-col gap-1.5 px-3 py-3 sm:px-4">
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
            ref={field}
            rows={1}
            value={text}
            onChange={(e) => {
              setText(e.target.value);
              resize();
            }}
            onKeyDown={(e) => {
              if (e.key === "Enter" && !e.shiftKey && !e.nativeEvent.isComposing) {
                e.preventDefault();
                submit();
              }
            }}
            placeholder={t("chat_placeholder")}
            autoComplete="off"
            className="min-h-12 flex-1 resize-none rounded-3xl border border-outline bg-surface-card px-5 py-3 text-ink shadow-sm transition-colors placeholder:text-ink-soft focus:border-primary"
          />
          <button
            type="submit"
            disabled={!canSend}
            aria-label={t("chat_send")}
            className={`flex h-12 w-12 shrink-0 items-center justify-center rounded-full text-on-primary transition-all duration-200 ${
              canSend
                ? "bg-primary shadow-[0_8px_18px_-6px_rgba(150,52,38,0.55)] hover:-translate-y-0.5 hover:bg-primary-hover active:scale-90"
                : "bg-primary/40"
            }`}
          >
            <SendHorizontal size={20} aria-hidden="true" />
          </button>
        </form>
        <p className="px-2 text-center text-xs text-ink-soft">
          {t("chat_retention").replace("{time}", t(`retention_${retentionHours}` as TextKey))}
        </p>
      </div>
    </div>
  );
}
