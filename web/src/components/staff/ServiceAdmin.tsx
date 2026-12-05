"use client";

import { useEffect, useState } from "react";
import { useLanguage, type TextKey } from "@/i18n/LanguageProvider";
import { getAdminServices, saveAdminService, type AdminService, type ServiceStatus, type ServiceType, type Town } from "@/api/client";
import { adminStyles as s } from "./adminStyles";

const TYPES: ServiceType[] = ["shelter", "one_stop_center", "police_gender_desk", "health_facility", "hotline"];
const TOWNS: Town[] = ["addis_ababa", "adama"];
const STATUSES: ServiceStatus[] = ["open", "full", "unknown"];

const blank = (): AdminService => ({
  entry_id: "", name: "", type: "shelter", town: "addis_ababa", phone: "", hours: "", serves: "",
  status: "unknown", verified: false, verified_by: "", last_verified: "",
});

// Service directory admin. A service reaches survivors only when it is marked as confirmed
// by phone, and that needs a phone number, a name and a date (PDR 11.3).
export default function ServiceAdmin() {
  const { t } = useLanguage();
  const [list, setList] = useState<AdminService[] | null | "error">(null);
  const [form, setForm] = useState<AdminService>(blank);
  const [note, setNote] = useState<"saved" | "error" | "required" | null>(null);
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    let active = true;
    getAdminServices().then((l) => active && setList(l)).catch(() => active && setList("error"));
    return () => {
      active = false;
    };
  }, []);

  const set = <K extends keyof AdminService>(key: K, value: AdminService[K]) => {
    setNote(null);
    setForm((f) => ({ ...f, [key]: value }));
  };
  const canVerify = form.phone.trim() !== "" && form.verified_by.trim() !== "" && form.last_verified !== "";

  async function save(e: React.FormEvent) {
    e.preventDefault();
    if (form.name.trim() === "") return setNote("required");
    setBusy(true);
    try {
      const saved = await saveAdminService({ ...form, name: form.name.trim(), verified: form.verified && canVerify });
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
          <table className="w-full min-w-[820px] border-collapse">
            <thead className="border-b border-line bg-surface-low">
              <tr>
                {(["svc_name", "svc_type", "town_label", "svc_phone", "svc_status", "svc_verified_by", "svc_last_verified", "admin_action"] as TextKey[]).map((k) => (
                  <th key={k} scope="col" className={s.th}>{t(k)}</th>
                ))}
              </tr>
            </thead>
            <tbody>
              {list.map((x) => (
                <tr key={x.entry_id} className="border-b border-line last:border-0">
                  <td className={`${s.td} font-semibold`}>{x.name}</td>
                  <td className={s.td}>{t(`type_${x.type}` as TextKey)}</td>
                  <td className={s.td}>{t(`town_${x.town}` as TextKey)}</td>
                  <td className={`${s.td} tabular-nums`}>{x.phone || "—"}</td>
                  <td className={s.td}>
                    <span className={`${s.badge} ${x.verified ? "border-emerald-200 bg-emerald-50 text-emerald-800" : "border-amber-200 bg-amber-50 text-amber-800"}`}>
                      {x.verified ? `${t("svc_visible")} · ${t(`status_${x.status}` as TextKey)}` : t("svc_hidden")}
                    </span>
                  </td>
                  <td className={s.td}>{x.verified ? x.verified_by : t("svc_not_verified")}</td>
                  <td className={`${s.td} tabular-nums`}>{x.verified ? x.last_verified : "—"}</td>
                  <td className={s.td}>
                    <button type="button" onClick={() => { setForm({ ...x }); setNote(null); }} className={s.link} aria-label={`${t("admin_edit")}: ${x.name}`}>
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
        <h2 className={s.h2}>{t(form.entry_id ? "svc_form_edit" : "svc_form_add")}</h2>
        <div className="grid grid-cols-1 gap-4 md:grid-cols-2">
          <label className={s.label}>{t("svc_name")}<input value={form.name} onChange={(e) => set("name", e.target.value)} className={s.input} maxLength={120} /></label>
          <label className={s.label}>{t("svc_type")}
            <select value={form.type} onChange={(e) => set("type", e.target.value as ServiceType)} className={s.input}>
              {TYPES.map((x) => <option key={x} value={x}>{t(`type_${x}` as TextKey)}</option>)}
            </select>
          </label>
          <label className={s.label}>{t("town_label")}
            <select value={form.town} onChange={(e) => set("town", e.target.value as Town)} className={s.input}>
              {TOWNS.map((x) => <option key={x} value={x}>{t(`town_${x}` as TextKey)}</option>)}
            </select>
          </label>
          <label className={s.label}>{t("svc_phone")}<input type="tel" value={form.phone} onChange={(e) => set("phone", e.target.value)} className={s.input} maxLength={30} /></label>
          <label className={s.label}>{t("svc_hours")}<input value={form.hours} onChange={(e) => set("hours", e.target.value)} className={s.input} maxLength={80} /></label>
          <label className={s.label}>{t("svc_serves")}<input value={form.serves} onChange={(e) => set("serves", e.target.value)} className={s.input} maxLength={120} /></label>
          <label className={s.label}>{t("svc_status")}
            <select value={form.status} onChange={(e) => set("status", e.target.value as ServiceStatus)} className={s.input}>
              {STATUSES.map((x) => <option key={x} value={x}>{t(`status_${x}` as TextKey)}</option>)}
            </select>
          </label>
          <label className={s.label}>{t("svc_verified_by")}<input value={form.verified_by} onChange={(e) => set("verified_by", e.target.value)} className={s.input} maxLength={80} /></label>
          <label className={s.label}>{t("svc_last_verified")}<input type="date" value={form.last_verified} onChange={(e) => set("last_verified", e.target.value)} className={s.input} /></label>
        </div>
        <label className="flex items-start gap-3 text-ink">
          <input type="checkbox" checked={form.verified && canVerify} disabled={!canVerify} onChange={(e) => set("verified", e.target.checked)} className="mt-1 h-5 w-5 accent-primary" />
          <span>
            <span className="font-semibold">{t("svc_verified_check")}</span>
            <span className="block text-sm text-ink-soft">{t("svc_verify_rule")}</span>
          </span>
        </label>
        <div className="flex flex-wrap items-center gap-3">
          <button type="submit" disabled={busy} className={s.primary}>{t("svc_save")}</button>
          <button type="button" onClick={() => { setForm(blank()); setNote(null); }} className={s.secondary}>{t("admin_clear")}</button>
          <span role="status" className="text-[15px] font-semibold text-ink">
            {note === "saved" ? t("admin_saved") : note === "error" ? t("admin_save_error") : note === "required" ? t("required_fields") : ""}
          </span>
        </div>
      </form>
    </div>
  );
}
