// MOCK ONLY. Stands in for the backend until POST /message is ready.
// In the real product the backend's danger rules decide the level, never this file.
// Replies here contain no laws, numbers or addresses on purpose: those must come
// from the reviewed library through the API (PDR NFR-12).
import type { Case, ConsentField, DangerLevel, Handoff, MessageResponse, Service, SharedFields } from "./client";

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

// ---- Sample directory ----
// SAMPLE entries only. They are NOT real services: no real names, addresses or phone numbers.
// Real entries come from the backend after a team member confirms each one by phone (PDR 11.3).
type Localized = { en: string; am: string };
type SampleService = Omit<Service, "name" | "address" | "hours" | "serves" | "verified_by"> & {
  name: Localized;
  address: Localized | null;
  hours: Localized;
  serves: Localized;
};

const NOT_VERIFIED: Localized = { en: "nobody yet (sample)", am: "ገና ማንም (ናሙና)" };
const ALL_DAY: Localized = { en: "24 hours, every day", am: "24 ሰዓት፣ በየቀኑ" };
const WOMEN_CHILDREN: Localized = { en: "Women and children", am: "ሴቶችና ሕፃናት" };

const SAMPLE_SERVICES: SampleService[] = [
  {
    entry_id: "sample-1", type: "shelter", town: "addis_ababa", status: "full", phone: null,
    name: { en: "Sample shelter A", am: "ናሙና መጠለያ ሀ" }, address: null,
    hours: ALL_DAY, serves: WOMEN_CHILDREN, last_verified: "2026-11-12", sample: true,
  },
  {
    entry_id: "sample-2", type: "one_stop_center", town: "addis_ababa", status: "open", phone: null,
    name: { en: "Sample one-stop center", am: "ናሙና የአንድ ማዕከል አገልግሎት" },
    address: { en: "Sample address, Addis Ababa", am: "ናሙና አድራሻ፣ አዲስ አበባ" },
    hours: ALL_DAY, serves: { en: "Women and girls who need urgent care", am: "አስቸኳይ እንክብካቤ የሚያስፈልጋቸው ሴቶችና ልጃገረዶች" },
    last_verified: "2026-11-12", sample: true,
  },
  {
    entry_id: "sample-3", type: "police_gender_desk", town: "addis_ababa", status: "unknown", phone: null,
    name: { en: "Sample police gender desk", am: "ናሙና የፖሊስ የሴቶች ጉዳይ ክፍል" },
    address: { en: "Sample address, Addis Ababa", am: "ናሙና አድራሻ፣ አዲስ አበባ" },
    hours: { en: "Monday to Friday, 8:30 to 17:30", am: "ከሰኞ እስከ ዓርብ፣ ከ2:30 እስከ 11:30" },
    serves: WOMEN_CHILDREN, last_verified: "2026-11-10", sample: true,
  },
  {
    entry_id: "sample-4", type: "health_facility", town: "adama", status: "unknown", phone: null,
    name: { en: "Sample health facility", am: "ናሙና የጤና ተቋም" },
    address: { en: "Sample address, Adama", am: "ናሙና አድራሻ፣ አዳማ" },
    hours: { en: "Every day, 8:00 to 20:00", am: "በየቀኑ፣ ከ2:00 እስከ 2:00 ማታ" },
    serves: { en: "Women who need medical care", am: "የሕክምና እንክብካቤ የሚያስፈልጋቸው ሴቶች" },
    last_verified: "2026-11-10", sample: true,
  },
  {
    entry_id: "sample-5", type: "shelter", town: "adama", status: "open", phone: null,
    name: { en: "Sample shelter B", am: "ናሙና መጠለያ ለ" }, address: null,
    hours: ALL_DAY, serves: WOMEN_CHILDREN, last_verified: "2026-11-08", sample: true,
  },
];

function localize(s: SampleService, lang: "en" | "am"): Service {
  return {
    ...s,
    name: s.name[lang],
    address: s.address ? s.address[lang] : null,
    hours: s.hours[lang],
    serves: s.serves[lang],
    verified_by: NOT_VERIFIED[lang],
  };
}

export async function mockGetServices(lang: "en" | "am"): Promise<Service[]> {
  await new Promise((r) => setTimeout(r, 300));
  return SAMPLE_SERVICES.map((s) => localize(s, lang));
}

// Next option: another service in the same town that is not marked full.
export async function mockReportFailure(service: Service, lang: "en" | "am"): Promise<Service | null> {
  await new Promise((r) => setTimeout(r, 300));
  const next = SAMPLE_SERVICES.find(
    (s) => s.town === service.town && s.entry_id !== service.entry_id && s.status !== "full",
  );
  return next ? localize(next, lang) : null;
}

// ---- Consent, handoff and the responder queue ----
// MOCK ONLY: nothing leaves the browser and no volunteer receives anything.
// SYNTHETIC cases: invented for the demo, not based on any real person.
const minutesAgo = (m: number) => new Date(Date.now() - m * 60000).toISOString();

function syntheticCase(n: number, level: DangerLevel, status: Case["status"], waited: number, shared: SharedFields): Case {
  const at = minutesAgo(waited);
  return {
    case_id: `demo-${n}`,
    level,
    status,
    created_at: at,
    shared,
    consent: { consent_id: `demo-consent-${n}`, given_at: at, fields_shared: Object.keys(shared) as ConsentField[] },
  };
}

let mockCases: Case[] = [
  syntheticCase(1, "high", "waiting", 260, { case_type: "domestic_violence", region: "addis_ababa", urgency: "today", contact_method: "Telegram, evenings only", help_wanted: "protection_info" }),
  syntheticCase(2, "high", "waiting", 165, { case_type: "sexual_violence", region: "adama", urgency: "today", help_wanted: "help_reporting" }),
  syntheticCase(3, "high", "accepted", 75, { case_type: "sextortion", region: "addis_ababa", urgency: "today", contact_method: "This chat only", help_wanted: "legal_advice" }),
  syntheticCase(4, "medium", "waiting", 190, { case_type: "domestic_violence", region: "adama", urgency: "this_week", help_wanted: "legal_advice" }),
  syntheticCase(5, "medium", "referred", 110, { case_type: "sextortion", region: "other", urgency: "this_week", help_wanted: "help_reporting" }),
  syntheticCase(6, "low", "accepted", 95, { case_type: "other", region: "addis_ababa", urgency: "not_urgent", help_wanted: "legal_advice" }),
  syntheticCase(7, "low", "declined", 40, { case_type: "other", urgency: "not_urgent", help_wanted: "other" }),
];

// Lets a staff tab see a demo case created in a survivor tab of the same browser.
// Nothing is written to storage: the message only reaches tabs that are open right now.
const demoChannel = typeof BroadcastChannel !== "undefined" ? new BroadcastChannel("dn_demo") : null;
demoChannel?.addEventListener("message", (e) => {
  const incoming = e.data?.newCase as Case | undefined;
  if (incoming && !mockCases.some((c) => c.case_id === incoming.case_id)) mockCases = [incoming, ...mockCases];
});

export async function mockShare(fields: SharedFields): Promise<Handoff> {
  await new Promise((r) => setTimeout(r, 500));
  const id = crypto.randomUUID();
  const now = new Date().toISOString();
  // Mock rule only. In the real product the backend's triage sets the danger level.
  const level: DangerLevel = fields.urgency === "today" ? "high" : fields.urgency === "this_week" ? "medium" : "low";
  const newCase: Case = {
    case_id: `mock-case-${id}`,
    level,
    status: "waiting",
    created_at: now,
    shared: fields,
    consent: { consent_id: `mock-consent-${id}`, given_at: now, fields_shared: Object.keys(fields) as ConsentField[] },
  };
  mockCases = [newCase, ...mockCases];
  demoChannel?.postMessage({ newCase });
  return { consent_id: newCase.consent.consent_id, case_id: newCase.case_id, status: "sent" };
}

export async function mockGetCases(): Promise<Case[]> {
  await new Promise((r) => setTimeout(r, 300));
  return mockCases.map((c) => ({ ...c }));
}
