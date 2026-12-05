"use client";

import { useSyncExternalStore } from "react";

// Her settings. The only things kept in browser storage are these and the language (PDR section 14).
export type RetentionHours = 1 | 6 | 24 | 72;
export type Settings = { retentionHours: RetentionHours; disguised: boolean };

export const RETENTION_OPTIONS: RetentionHours[] = [1, 6, 24, 72];
const DEFAULTS: Settings = { retentionHours: 24, disguised: false }; // 24 hours is the PDR default
const STORAGE_KEY = "dn_prefs"; // neutral name: must not reveal the app

let current: Settings = DEFAULTS;
let loaded = false;
const listeners = new Set<() => void>();

function load(): Settings {
  if (loaded) return current;
  loaded = true;
  try {
    const saved = JSON.parse(window.localStorage.getItem(STORAGE_KEY) ?? "{}");
    current = {
      retentionHours: RETENTION_OPTIONS.includes(saved.retentionHours) ? saved.retentionHours : DEFAULTS.retentionHours,
      disguised: saved.disguised === true,
    };
  } catch {
    current = DEFAULTS; // storage blocked or broken: use defaults
  }
  return current;
}

export function getSettings(): Settings {
  return typeof window === "undefined" ? DEFAULTS : load();
}

export function updateSettings(patch: Partial<Settings>) {
  current = { ...load(), ...patch };
  try {
    window.localStorage.setItem(STORAGE_KEY, JSON.stringify(current));
  } catch {
    /* storage blocked: the setting lasts for this visit only */
  }
  listeners.forEach((l) => l());
}

// Back to defaults in memory. Used after "Delete everything now" has cleared storage.
export function resetSettings() {
  current = DEFAULTS;
  loaded = true;
  listeners.forEach((l) => l());
}

export function useSettings(): Settings {
  return useSyncExternalStore(
    (l) => {
      listeners.add(l);
      return () => listeners.delete(l);
    },
    getSettings,
    () => DEFAULTS,
  );
}
