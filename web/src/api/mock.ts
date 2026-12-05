// MOCK ONLY. Stands in for the backend until POST /message is ready.
// In the real product the backend's danger rules decide the level, never this file.
// Replies here contain no laws, numbers or addresses on purpose: those must come
// from the reviewed library through the API (PDR NFR-12).
import type {
  AdminService,
  AuditEntry,
  Case,
  CaseAction,
  ConsentField,
  DangerLevel,
  Handoff,
  HandoffStatus,
  Insights,
  LawEntry,
  MessageResponse,
  RightsAnswer,
  RightsTopic,
  Service,
  SharedFields,
} from "./client";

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
    activity: [
      { at, action: "consent_given" },
      ...(status === "waiting" ? [] : [{ at: minutesAgo(Math.floor(waited / 2)), action: status } as const]),
    ],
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

// Keeps demo cases in step between tabs of the same browser (a survivor tab and a staff tab).
// Nothing is written to storage: the message only reaches tabs that are open right now.
const demoChannel = typeof BroadcastChannel !== "undefined" ? new BroadcastChannel("dn_demo") : null;
let mockRevoked: AuditEntry[] = [];
demoChannel?.addEventListener("message", (e) => {
  if (Array.isArray(e.data?.cases)) mockCases = e.data.cases as Case[];
  if (Array.isArray(e.data?.revoked)) mockRevoked = e.data.revoked as AuditEntry[];
});
const syncTabs = () => demoChannel?.postMessage({ cases: mockCases, revoked: mockRevoked });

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
    activity: [{ at: now, action: "consent_given" }],
  };
  mockCases = [newCase, ...mockCases];
  syncTabs();
  return { consent_id: newCase.consent.consent_id, case_id: newCase.case_id, status: "sent" };
}

export async function mockGetCases(): Promise<Case[]> {
  await new Promise((r) => setTimeout(r, 300));
  return mockCases.map((c) => ({ ...c }));
}

const replaceCase = (next: Case) => {
  mockCases = mockCases.map((c) => (c.case_id === next.case_id ? next : c));
  syncTabs();
  return { ...next };
};

// Opening a case records a "viewed" entry once, like the backend's audit log would.
export async function mockGetCase(caseId: string): Promise<Case | null> {
  await new Promise((r) => setTimeout(r, 300));
  const found = mockCases.find((c) => c.case_id === caseId);
  if (!found) return null;
  if (found.activity.some((a) => a.action === "viewed")) return { ...found };
  return replaceCase({ ...found, activity: [...found.activity, { at: new Date().toISOString(), action: "viewed" }] });
}

export async function mockUpdateCase(caseId: string, action: CaseAction, note: string): Promise<Case> {
  await new Promise((r) => setTimeout(r, 400));
  const found = mockCases.find((c) => c.case_id === caseId);
  if (!found) throw new Error("case not found");
  const status = ({ accept: "accepted", decline: "declined", refer: "referred" } as const)[action];
  return replaceCase({
    ...found,
    status,
    activity: [...found.activity, { at: new Date().toISOString(), action: status, ...(note ? { note } : {}) }],
  });
}

// What the survivor sees on her status page.
export async function mockGetHandoffStatus(caseId: string): Promise<HandoffStatus> {
  await new Promise((r) => setTimeout(r, 300));
  const found = mockCases.find((c) => c.case_id === caseId);
  if (!found) return "sent";
  if (found.status !== "waiting") return found.status;
  return found.activity.some((a) => a.action === "viewed") ? "seen" : "sent";
}

// Withdrawing consent removes the case from the responder queue.
export async function mockRevoke(consentId: string): Promise<void> {
  const gone = mockCases.find((c) => c.consent.consent_id === consentId);
  if (gone) {
    mockRevoked = [
      ...mockRevoked,
      { log_id: `${gone.case_id}-revoked`, at: new Date().toISOString(), actor: null, action: "consent_revoked", case_id: gone.case_id },
    ];
  }
  mockCases = mockCases.filter((c) => c.consent.consent_id !== consentId);
  syncTabs();
}

// ---- Dashboard ----
// SYNTHETIC numbers, invented for the demo. They describe no real people or places.
// Three groups are deliberately under 5 to prove the page hides them.
export async function mockGetInsights(lang: "en" | "am"): Promise<Insights> {
  await new Promise((r) => setTimeout(r, 300));
  const flag = (en: string, am: string) => (lang === "am" ? am : en);
  return {
    synthetic: true,
    min_group: 5,
    kpis: { cases: 418, median_minutes_to_referral: 135, failed_referral_share: 0.18 },
    by_region_type: [
      { region: "addis_ababa", case_type: "domestic_violence", count: 88 },
      { region: "addis_ababa", case_type: "sexual_violence", count: 44 },
      { region: "addis_ababa", case_type: "sextortion", count: 32 },
      { region: "oromia", case_type: "domestic_violence", count: 62 },
      { region: "oromia", case_type: "sexual_violence", count: 26 },
      { region: "oromia", case_type: "sextortion", count: 14 },
      { region: "amhara", case_type: "domestic_violence", count: 40 },
      { region: "amhara", case_type: "sexual_violence", count: 18 },
      { region: "amhara", case_type: "sextortion", count: 10 },
      { region: "sidama", case_type: "domestic_violence", count: 29 },
      { region: "sidama", case_type: "sexual_violence", count: 13 },
      { region: "sidama", case_type: "sextortion", count: 7 },
      { region: "tigray", case_type: "domestic_violence", count: 20 },
      { region: "tigray", case_type: "sexual_violence", count: 9 },
      { region: "tigray", case_type: "sextortion", count: 3 }, // under 5: must never be shown
    ],
    failed_by_region: [
      { region: "addis_ababa", referrals: 120, failed: 29 },
      { region: "oromia", referrals: 85, failed: 18 },
      { region: "amhara", referrals: 60, failed: 9 },
      { region: "sidama", referrals: 41, failed: 6 },
      { region: "tigray", referrals: 30, failed: 5 },
    ],
    referral_gaps: [
      { region: "addis_ababa", service_type: "shelter", reason: "full", count: 24 },
      { region: "oromia", service_type: "one_stop_center", reason: "too_far", count: 18 },
      { region: "amhara", service_type: "police_gender_desk", reason: "no_answer", count: 9 },
      { region: "sidama", service_type: "shelter", reason: "closed", count: 6 },
      { region: "tigray", service_type: "health_facility", reason: "no_answer", count: 2 }, // under 5: hidden
    ],
    legal_gap_flags: [
      {
        flag_id: "demo-flag-1",
        count: 14,
        note: flag(
          "Threat to share private images when nothing has been shared yet: no clear provision found in the library.",
          "የግል ምስሎችን አሰራጫለሁ ብሎ ማስፈራራት (ገና ምንም ሳይሰራጭ)፦ በቤተ-መጻሕፍቱ ውስጥ ግልጽ ድንጋጌ አልተገኘም።",
        ),
      },
      {
        flag_id: "demo-flag-2",
        count: 9,
        note: flag(
          "Punishment at work after reporting harassment: no matching entry in the library.",
          "ትንኮሳን ካመለከቱ በኋላ በሥራ ቦታ የሚደርስ ቅጣት፦ በቤተ-መጻሕፍቱ ውስጥ ተዛማጅ መረጃ የለም።",
        ),
      },
      {
        flag_id: "demo-flag-3",
        count: 6,
        note: flag(
          "Protection from a partner when the couple is not married: no clear provision found in the library.",
          "ያልተጋቡ ጥንዶች ሲሆኑ ከአጋር የሚደረግ ጥበቃ፦ በቤተ-መጻሕፍቱ ውስጥ ግልጽ ድንጋጌ አልተገኘም።",
        ),
      },
      { flag_id: "demo-flag-4", count: 2, note: flag("Hidden sample flag.", "የተደበቀ ናሙና።") }, // under 5: hidden
    ],
  };
}

// ---- Audit log ----
// Built from what really happened to the demo cases, so actions taken in the demo show up here.
// Staff names are placeholders: no real person or partner organisation is named.
export async function mockGetAuditLog(): Promise<AuditEntry[]> {
  await new Promise((r) => setTimeout(r, 300));
  const fromCases = mockCases.flatMap((c, n) =>
    c.activity.map((a, i): AuditEntry => ({
      log_id: `${c.case_id}-${i}`,
      at: a.at,
      actor: a.action === "consent_given" ? null : `Demo responder ${(n % 2) + 1}`,
      action: a.action,
      case_id: c.case_id,
    })),
  );
  return [...fromCases, ...mockRevoked].sort((a, b) => b.at.localeCompare(a.at));
}

// ---- Admin ----
// SAMPLE entries only: no real service, phone number, law or article is listed here.
let adminServices: AdminService[] = SAMPLE_SERVICES.map((s) => ({
  entry_id: s.entry_id,
  name: s.name.en,
  type: s.type,
  town: s.town,
  phone: "",
  hours: s.hours.en,
  serves: s.serves.en,
  status: s.status,
  verified: false,
  verified_by: "",
  last_verified: "",
}));

let adminLaws: LawEntry[] = ["A", "B", "C"].map((letter, i) => ({
  entry_id: `sample-law-${i + 1}`,
  law_name: `Sample law ${letter} (not a real law)`,
  article: "Article number goes here",
  version_date: "",
  summary_en: "",
  summary_am: "",
  reviewed: false,
  reviewer: "",
  review_date: "",
}));

const pause = () => new Promise((r) => setTimeout(r, 300));

export async function mockAdminServices(): Promise<AdminService[]> {
  await pause();
  return adminServices.map((s) => ({ ...s }));
}
export async function mockSaveService(entry: AdminService): Promise<AdminService> {
  await pause();
  const saved = { ...entry, entry_id: entry.entry_id || `new-service-${crypto.randomUUID()}` };
  adminServices = entry.entry_id ? adminServices.map((s) => (s.entry_id === saved.entry_id ? saved : s)) : [...adminServices, saved];
  return { ...saved };
}
export async function mockAdminLaws(): Promise<LawEntry[]> {
  await pause();
  return adminLaws.map((l) => ({ ...l }));
}
export async function mockSaveLaw(entry: LawEntry): Promise<LawEntry> {
  await pause();
  const saved = { ...entry, entry_id: entry.entry_id || `new-law-${crypto.randomUUID()}` };
  adminLaws = entry.entry_id ? adminLaws.map((l) => (l.entry_id === saved.entry_id ? saved : l)) : [...adminLaws, saved];
  return { ...saved };
}

// ---- Know my rights ----
// MOCK ONLY. This is placeholder wording, NOT legal information: it names no real law or article.
// Real answers come from the backend, built only from law entries a lawyer has reviewed (PDR NFR-12).
// "Something else" (or no topic) returns the not-found state so that path can be shown too.
export async function mockGetRights(topic: RightsTopic | null, lang: "en" | "am"): Promise<RightsAnswer> {
  await new Promise((r) => setTimeout(r, 500));
  if (!topic || topic === "other") return { found: false, is_crime: "", rights: [], next_steps: [], sources: [] };
  const en = lang === "en";
  return {
    found: true,
    sample: true,
    is_crime: en
      ? "Sample text: a plain answer about whether this is a crime will appear here."
      : "ናሙና ጽሑፍ፦ ይህ ወንጀል መሆን አለመሆኑን የሚገልጽ ቀላል መልስ እዚህ ይታያል።",
    rights: en
      ? ["Sample text: your first right will be listed here.", "Sample text: your second right will be listed here."]
      : ["ናሙና ጽሑፍ፦ የመጀመሪያው መብትሽ እዚህ ይዘረዘራል።", "ናሙና ጽሑፍ፦ ሁለተኛው መብትሽ እዚህ ይዘረዘራል።"],
    next_steps: en
      ? ["Sample text: the first possible step will be described here.", "Sample text: the second possible step will be described here."]
      : ["ናሙና ጽሑፍ፦ የመጀመሪያው ሊወሰድ የሚችል እርምጃ እዚህ ይገለጻል።", "ናሙና ጽሑፍ፦ ሁለተኛው ሊወሰድ የሚችል እርምጃ እዚህ ይገለጻል።"],
    sources: [
      en
        ? { title: "Sample source (not a real law)", article: "article number shown here", date: "version date shown here" }
        : { title: "ናሙና ምንጭ (እውነተኛ ሕግ አይደለም)", article: "የአንቀጽ ቁጥር እዚህ ይታያል", date: "የወጣበት ቀን እዚህ ይታያል" },
    ],
  };
}
