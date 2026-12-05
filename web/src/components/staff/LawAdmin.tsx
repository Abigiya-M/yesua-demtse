"use client";

import { useEffect, useState } from "react";
import { useLanguage, type TextKey } from "@/i18n/LanguageProvider";
import { getLawEntries, saveLawEntry, type LawEntry } from "@/api/client";
import { adminStyles as s } from "./adminStyles";

const blank = (): LawEntry => ({
  entry_id: "", law_name: "", article: "", version_date: "", summary_en: "", summary_am: "",
  reviewed: false, reviewer: "", review_date: "",
});

// Law library admin. An entry can only be marked as reviewed when it names the reviewer,
// the review date and both plain-language summaries. Unreviewed entries are never used
// in an answer to a survivor (PDR 11.2, NFR-12).
export default function LawAdmin() {
  const { t } = useLanguage();
  const [list, setList] = useState<LawEntry[] | null | "error">(null);
  const [form, setForm] = useState<LawEntry>(blank);
  const [note, setNote] = useState<"saved" | "error" | "required" | null>(null);
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    let active = true;
    getLawEntries().then((l) => active && setList(l)).catch(() => active && setList("error"));
    return () => {
      active = false;
    };
  }, []);

  const set = <K extends keyof LawEntry>(key: K, value: LawEntry[K]) => {
    setNote(null);
    setForm((f) => ({ ...f, [key]: value }));
  };
  const canReview =
    form.reviewer.trim() !== "" && form.review_date !== "" && form.summary_en.trim() !== "" && form.summary_am.trim() !== "";

  async function save(e: React.FormEvent) {
    e.preventDefault();
    if (form.law_name.trim() === "" || form.article.trim() === "") return setNote("required");
    setBusy(true);
    try {
      const saved = await saveLawEntry({ ...form, reviewed: form.reviewed && canReview });
      setList((l) => (Array.isArray(l) ? (l.some((x) => x.entry_id === saved.entry_id) ? l.map((x) => (x.entry_id === saved.entry_id ? saved : x)) : [...l, saved]) : l));
      setForm(blank());
      setNote("saved");
    } catch {
      setNote("error");
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="flex flex-col gap-6">
      <section className="overflow-x-auto rounded-lg border border-line bg-surface-card">
        {list === "error" ? (
          <p role="alert" className="p-5 text-ink">{t("admin_error")}</p>
        ) : list === null ? (
          <p className="p-5 text-ink-soft">{t("loading")}</p>
        ) : (
          <table className="w-full min-w-[760px] border-collapse">
            <thead className="border-b border-line bg-surface-low">
              <tr>
                {(["law_name", "law_article", "law_version", "law_reviewer", "law_review_date", "law_status", "admin_action"] as TextKey[]).map((k) => (
                  <th key={k} scope="col" className={s.th}>{t(k)}</th>
                ))}
              </tr>
            </thead>
            <tbody>
              {list.map((x) => (
                <tr key={x.entry_id} className="border-b border-line last:border-0">
                  <td className={`${s.td} font-semibold`}>{x.law_name}</td>
                  <td className={s.td}>{x.article}</td>
                  <td className={`${s.td} tabular-nums`}>{x.version_date || "—"}</td>
                  <td className={s.td}>{x.reviewed ? x.reviewer : "—"}</td>
                  <td className={`${s.td} tabular-nums`}>{x.reviewed ? x.review_date : "—"}</td>
                  <td className={s.td}>
                    <span className={`${s.badge} ${x.reviewed ? "border-emerald-200 bg-emerald-50 text-emerald-800" : "border-amber-200 bg-amber-50 text-amber-800"}`}>
                      {t(x.reviewed ? "law_reviewed" : "law_needs_review")}
                    </span>
                  </td>
                  <td className={s.td}>
                    <button type="button" onClick={() => { setForm({ ...x }); setNote(null); }} className={s.link} aria-label={`${t("admin_edit")}: ${x.law_name}, ${x.article}`}>
                      {t("admin_edit")}
                    </button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </section>

      <form onSubmit={save} className={s.card} noValidate>
        <h2 className={s.h2}>{t(form.entry_id ? "law_form_edit" : "law_form_add")}</h2>
        <div className="grid grid-cols-1 gap-4 md:grid-cols-2">
          <label className={s.label}>{t("law_name")}<input value={form.law_name} onChange={(e) => set("law_name", e.target.value)} className={s.input} maxLength={160} /></label>
          <label className={s.label}>{t("law_article")}<input value={form.article} onChange={(e) => set("article", e.target.value)} className={s.input} maxLength={60} /></label>
          <label className={s.label}>{t("law_version")}<input type="date" value={form.version_date} onChange={(e) => set("version_date", e.target.value)} className={s.input} /></label>
          <span className="hidden md:block" />
          <label className={s.label}>{t("law_summary_en")}<textarea rows={4} value={form.summary_en} onChange={(e) => set("summary_en", e.target.value)} className={`${s.input} py-2`} lang="en" /></label>
          <label className={s.label}>{t("law_summary_am")}<textarea rows={4} value={form.summary_am} onChange={(e) => set("summary_am", e.target.value)} className={`${s.input} py-2`} lang="am" /></label>
          <label className={s.label}>{t("law_reviewer")}<input value={form.reviewer} onChange={(e) => set("reviewer", e.target.value)} className={s.input} maxLength={80} /></label>
          <label className={s.label}>{t("law_review_date")}<input type="date" value={form.review_date} onChange={(e) => set("review_date", e.target.value)} className={s.input} /></label>
        </div>
        <label className="flex items-start gap-3 text-ink">
          <input type="checkbox" checked={form.reviewed && canReview} disabled={!canReview} onChange={(e) => set("reviewed", e.target.checked)} className="mt-1 h-5 w-5 accent-primary" />
          <span>
            <span className="font-semibold">{t("law_reviewed_check")}</span>
            <span className="block text-sm text-ink-soft">{t("law_review_rule")}</span>
          </span>
        </label>
        <div className="flex flex-wrap items-center gap-3">
          <button type="submit" disabled={busy} className={s.primary}>{t("law_save")}</button>
          <button type="button" onClick={() => { setForm(blank()); setNote(null); }} className={s.secondary}>{t("admin_clear")}</button>
          <span role="status" className="text-[15px] font-semibold text-ink">
            {note === "saved" ? t("admin_saved") : note === "error" ? t("admin_save_error") : note === "required" ? t("required_fields") : ""}
          </span>
        </div>
      </form>
    </div>
  );
}
