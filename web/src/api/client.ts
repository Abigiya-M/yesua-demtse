// All backend calls go through this file (PDR section 9).
import { mockSendMessage } from "./mock";

// Set NEXT_PUBLIC_API_BASE (for example http://localhost:8000) to use the real backend.
// When it is empty the app uses built-in mock replies.
export const API_BASE = process.env.NEXT_PUBLIC_API_BASE ?? "";
export const USE_MOCKS = API_BASE === "";

export type DangerLevel = "low" | "medium" | "high";
export type ReplyOption = "know_rights" | "find_shelter" | "legal_volunteer" | "get_help";

export type Source = {
  title: string; // law name or service name
  article?: string;
  date?: string; // version date or last-verified date
};

// Shape agreed with the backend team for POST /message. Update both sides together.
export type MessageResponse = {
  session_id: string;
  reply: string; // empty string means the system is not sure
  level: DangerLevel;
  escalate: boolean; // true: show emergency numbers first
  sources: Source[];
  options: ReplyOption[];
};

export async function sendMessage(
  sessionId: string | null,
  text: string,
  lang: "en" | "am",
): Promise<MessageResponse> {
  if (USE_MOCKS) return mockSendMessage(sessionId, text, lang);

  const res = await fetch(`${API_BASE}/message`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ session_id: sessionId, text, channel: "web", language: lang }),
  });
  if (!res.ok) throw new Error(`POST /message failed: ${res.status}`);
  return res.json();
}
