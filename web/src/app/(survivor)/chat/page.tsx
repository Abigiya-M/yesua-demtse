"use client";

import Link from "next/link";
import { useEffect, useRef, useState } from "react";
import { ArrowLeft } from "lucide-react";
import { useLanguage } from "@/i18n/LanguageProvider";
import { sendMessage, type MessageResponse } from "@/api/client";
import { getSessionId, setSessionId } from "@/lib/session";
import { getSettings } from "@/lib/settings";
import PageHeader from "@/components/PageHeader";
import ReplyCard from "@/components/chat/ReplyCard";
import Composer from "@/components/chat/Composer";

type ChatItem =
  | { id: string; kind: "user"; text: string }
  | { id: string; kind: "reply"; response: MessageResponse }
  | { id: string; kind: "error" };

// Chat (PDR 6.1). Messages live in memory only: nothing is written to browser storage,
// so closing the tab or using Quick exit leaves no trace on the phone.
export default function ChatPage() {
  const { t, lang } = useLanguage();
  const [items, setItems] = useState<ChatItem[]>([]);
  const [waiting, setWaiting] = useState(false);
  const nextId = useRef(0);
  const endRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    if (items.length > 0) endRef.current?.scrollIntoView({ behavior: "smooth", block: "end" });
  }, [items, waiting]);

  const newId = () => `m${nextId.current++}`;

  async function handleSend(text: string) {
    setItems((prev) => [...prev, { id: newId(), kind: "user", text }]);
    setWaiting(true);
    try {
      const response = await sendMessage(getSessionId(), text, lang, getSettings().retentionHours);
      setSessionId(response.session_id);
      setItems((prev) => [...prev, { id: newId(), kind: "reply", response }]);
    } catch {
      setItems((prev) => [...prev, { id: newId(), kind: "error" }]);
    } finally {
      setWaiting(false);
    }
  }

  const lastReplyId = [...items].reverse().find((i) => i.kind === "reply")?.id;

  return (
    <div className="flex min-h-[calc(100dvh-3rem)] flex-col">
      <PageHeader />

      <div className="border-b border-line bg-surface-low">
        <div className="mx-auto grid h-12 max-w-xl grid-cols-3 items-center px-4">
          <Link
            href="/"
            className="inline-flex items-center gap-1.5 justify-self-start text-[15px] font-semibold text-primary underline-offset-4 hover:underline"
          >
            <ArrowLeft size={18} aria-hidden="true" />
            {t("back")}
          </Link>
          <h1 className="justify-self-center whitespace-nowrap text-[15px] font-semibold text-ink">
            {t("chat_title")}
          </h1>
        </div>
      </div>

      <main className="mx-auto flex w-full max-w-xl flex-1 flex-col gap-4 px-4 py-5" aria-live="polite">
        <div className="flex justify-start">
          <p className="max-w-[92%] rounded-lg rounded-bl-sm border border-line bg-surface-card p-4 text-pretty text-ink">
            {t("chat_welcome")}
          </p>
        </div>

        {items.map((item) => {
          if (item.kind === "user") {
            return (
              <div key={item.id} className="flex justify-end">
                <p className="max-w-[85%] whitespace-pre-line rounded-lg rounded-br-sm bg-primary px-4 py-3 text-pretty text-on-primary shadow-[0_6px_16px_-4px_rgba(150,52,38,0.28)]">
                  <span className="sr-only">{t("chat_you")}: </span>
                  {item.text}
                </p>
              </div>
            );
          }
          if (item.kind === "error") {
            return (
              <p key={item.id} role="alert" className="rounded-lg border border-primary bg-[#fbece6] p-4 text-ink">
                {t("chat_error")}
              </p>
            );
          }
          return (
            <ReplyCard
              key={item.id}
              id={item.id}
              response={item.response}
              showOptions={item.id === lastReplyId && !waiting}
            />
          );
        })}

        {waiting && <p className="text-sm text-ink-soft">{t("chat_typing")}</p>}
        <div ref={endRef} />
      </main>

      <Composer onSend={handleSend} disabled={waiting} />
    </div>
  );
}
