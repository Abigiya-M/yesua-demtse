// The responder's sign-in for this browser tab. Kept in sessionStorage, so it ends when the tab closes.
// This file is only used by the staff pages: nothing here ever runs on a survivor's phone.
import type { StaffSession } from "@/api/client";

const KEY = "dn_staff";

export function getStaffSession(): StaffSession | null {
  if (typeof window === "undefined") return null;
  try {
    const saved = JSON.parse(window.sessionStorage.getItem(KEY) ?? "null");
    return saved && typeof saved.token === "string" ? (saved as StaffSession) : null;
  } catch {
    return null;
  }
}

export function setStaffSession(session: StaffSession | null) {
  try {
    if (session) window.sessionStorage.setItem(KEY, JSON.stringify(session));
    else window.sessionStorage.removeItem(KEY);
  } catch {
    /* storage blocked: the responder will have to sign in again */
  }
}
