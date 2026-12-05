// MOCK ONLY. Stands in for the backend until POST /message is ready.
// In the real product the backend's danger rules decide the level, never this file.
// Replies here contain no laws, numbers or addresses on purpose: those must come
// from the reviewed library through the API (PDR NFR-12).
import type { MessageResponse } from "./client";

const DANGER_WORDS = [
  "danger", "scared", "afraid", "kill", "weapon", "right now", "hurt me",
  "አደጋ", "ፈራሁ", "ፈርቻለሁ", "ይገድለኛል",
];

const REPLIES = {
  en: {
    high: "Your safety comes first. If you are in danger now, you can call one of the numbers above. When you are ready, you can choose an option below.",
    normal: "Thank you for telling me. What happened is not your fault. You can choose a next step below, or keep writing.",
  },
  am: {
    high: "ደህንነትሽ ይቀድማል። አሁን አደጋ ላይ ከሆንሽ ከላይ ባሉት ቁጥሮች መደወል ትችያለሽ። ዝግጁ ስትሆኚ ከታች አንዱን አማራጭ መምረጥ ትችያለሽ።",
    normal: "ስለነገርሽኝ አመሰግናለሁ። የደረሰብሽ ነገር ያንቺ ጥፋት አይደለም። ከታች ቀጣይ እርምጃ መምረጥ ወይም መጻፍ መቀጠል ትችያለሽ።",
  },
};

export async function mockSendMessage(
  sessionId: string | null,
  text: string,
  lang: "en" | "am",
): Promise<MessageResponse> {
  await new Promise((r) => setTimeout(r, 500));
  const lower = text.toLowerCase();
  const high = DANGER_WORDS.some((w) => lower.includes(w));

  return {
    session_id: sessionId ?? crypto.randomUUID(),
    reply: REPLIES[lang][high ? "high" : "normal"],
    level: high ? "high" : "medium",
    escalate: high,
    sources: [],
    options: high
      ? ["find_shelter", "legal_volunteer", "get_help"]
      : ["know_rights", "find_shelter", "legal_volunteer"],
  };
}
