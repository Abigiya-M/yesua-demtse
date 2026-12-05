"use client";

import { useEffect } from "react";
import { useSettings } from "@/lib/settings";
import SafetyBar from "./SafetyBar";
import Disguise from "./Disguise";

// Wraps every survivor page. In disguised mode the app is not rendered at all:
// only the weather page is on screen, with no safety bar and no app text in the page.
export default function SurvivorShell({ children }: { children: React.ReactNode }) {
  const { disguised } = useSettings();

  // The "dn-cover" class is set before first paint by a small script in the root layout,
  // so a reload in disguised mode never flashes the real app. Keep it in step here.
  useEffect(() => {
    document.documentElement.classList.toggle("dn-cover", disguised);
  }, [disguised]);

  if (disguised) return <Disguise />;

  return (
    <div data-app>
      <SafetyBar />
      <div className="pt-12">{children}</div>
    </div>
  );
}
