import type { MouseEvent } from "react";

// Small pointer helpers for the landing page. They only set CSS variables; the look lives in globals.css.

const calm = () => typeof window !== "undefined" && window.matchMedia("(prefers-reduced-motion: reduce)").matches;

// Soft glow that follows the cursor over a card (class "spotlight").
export function trackPointer(e: MouseEvent<HTMLElement>) {
  const box = e.currentTarget.getBoundingClientRect();
  e.currentTarget.style.setProperty("--mx", `${e.clientX - box.left}px`);
  e.currentTarget.style.setProperty("--my", `${e.clientY - box.top}px`);
}

// Leans a card a few degrees toward the cursor (class "tilt").
export function tiltToward(e: MouseEvent<HTMLElement>) {
  if (calm()) return;
  const box = e.currentTarget.getBoundingClientRect();
  const x = (e.clientX - box.left) / box.width - 0.5;
  const y = (e.clientY - box.top) / box.height - 0.5;
  e.currentTarget.style.setProperty("--ry", `${(x * 9).toFixed(2)}deg`);
  e.currentTarget.style.setProperty("--rx", `${(-y * 7).toFixed(2)}deg`);
}

export function tiltReset(e: MouseEvent<HTMLElement>) {
  e.currentTarget.style.setProperty("--rx", "0deg");
  e.currentTarget.style.setProperty("--ry", "0deg");
}
