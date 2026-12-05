"use client";

import { useEffect, useRef, useState } from "react";
import { CloudRain, CloudSun, Sun, type LucideIcon } from "lucide-react";
import { updateSettings } from "@/lib/settings";

// Disguised mode (PDR FR-13): an ordinary weather page with no sign of the app.
// It is not a real forecast. It is always in English and never mentions the app.
// Tapping the word "Weather" three times within 1.5 seconds returns to the app.
const FORECAST: { icon: LucideIcon; high: number; low: number }[] = [
  { icon: CloudSun, high: 24, low: 12 },
  { icon: Sun, high: 25, low: 13 },
  { icon: CloudSun, high: 23, low: 12 },
  { icon: CloudRain, high: 20, low: 11 },
  { icon: Sun, high: 24, low: 13 },
];

export default function Disguise() {
  const taps = useRef<number[]>([]);
  const [now, setNow] = useState<Date | null>(null);

  useEffect(() => {
    setNow(new Date());
    // Keep the browser tab saying "Weather", even if the framework resets the title.
    const previousTitle = document.title;
    const keepTitle = () => {
      if (document.title !== "Weather") document.title = "Weather";
    };
    keepTitle();
    const observer = new MutationObserver(keepTitle);
    observer.observe(document.head, { childList: true, subtree: true, characterData: true });
    return () => {
      observer.disconnect();
      document.title = previousTitle === "Weather" ? "Daily notes" : previousTitle;
    };
  }, []);

  function onTitleTap() {
    const t = Date.now();
    taps.current = [...taps.current.filter((x) => t - x < 1500), t];
    if (taps.current.length >= 3) {
      taps.current = [];
      updateSettings({ disguised: false });
    }
  }

  const day = (offset: number, options: Intl.DateTimeFormatOptions) =>
    now ? new Intl.DateTimeFormat("en-GB", options).format(new Date(now.getTime() + offset * 86400000)) : "";

  return (
    <div className="min-h-dvh bg-slate-100 font-sans text-slate-900">
      <div className="mx-auto flex max-w-md flex-col">
        <header className="sticky top-0 z-10 flex items-center justify-between border-b border-slate-200 bg-slate-50 px-4 py-3.5">
          <h1 onClick={onTitleTap} className="cursor-default select-none text-lg font-semibold">
            Weather
          </h1>
          <span className="text-[13px] tabular-nums text-slate-500">
            {now && `Updated ${day(0, { hour: "numeric", minute: "2-digit", hour12: true })}`}
          </span>
        </header>

        <main className="flex flex-col gap-4 px-4 py-5">
          <section aria-label="Current weather in Addis Ababa" className="flex flex-col gap-4 rounded-lg bg-blue-700 p-5 text-slate-50 shadow-sm">
            <div className="flex items-start justify-between gap-3">
              <div>
                <p className="text-[13px] text-blue-100">Today · {day(0, { weekday: "long", day: "numeric", month: "short" })}</p>
                <h2 className="text-[22px] font-semibold">Addis Ababa</h2>
              </div>
              <CloudSun size={40} aria-hidden="true" className="text-blue-100" />
            </div>
            <div className="flex items-center justify-between gap-4">
              <p className="text-5xl font-semibold tabular-nums">22°C</p>
              <div className="text-right">
                <p className="font-semibold">Partly cloudy</p>
                <p className="text-[13px] tabular-nums text-blue-100">H: 24° · L: 12°</p>
              </div>
            </div>
            <dl className="grid grid-cols-3 gap-2 border-t border-blue-600 pt-3 text-center">
              {[
                ["Feels like", "21°C"],
                ["Humidity", "54%"],
                ["Wind", "11 km/h"],
              ].map(([label, value]) => (
                <div key={label}>
                  <dt className="text-xs font-medium text-blue-100">{label}</dt>
                  <dd className="text-sm font-semibold tabular-nums">{value}</dd>
                </div>
              ))}
            </dl>
          </section>

          <section aria-label="5-day forecast" className="flex flex-col gap-3 rounded-lg border border-slate-200 bg-slate-50 p-4">
            <div className="flex items-center justify-between">
              <h2 className="font-semibold">5-day forecast</h2>
              <span className="text-[13px] text-slate-500">Addis Ababa</span>
            </div>
            <ul className="grid grid-cols-5 gap-2 text-center">
              {FORECAST.map((f, i) => (
                <li
                  key={i}
                  className={`flex flex-col items-center gap-1.5 rounded-md border px-1 py-2.5 ${
                    i === 0 ? "border-blue-200 bg-blue-50" : "border-slate-200 bg-slate-50"
                  }`}
                >
                  <span className={`text-xs font-medium ${i === 0 ? "text-blue-700" : "text-slate-700"}`}>
                    {i === 0 ? "Today" : day(i, { weekday: "short" })}
                  </span>
                  <f.icon size={24} aria-hidden="true" className="text-blue-600" />
                  <span className="text-sm font-semibold tabular-nums">{f.high}°</span>
                  <span className="text-[13px] tabular-nums text-slate-500">{f.low}°</span>
                </li>
              ))}
            </ul>
          </section>

          <section aria-label="Other cities" className="flex flex-col gap-2.5">
            <h2 className="px-0.5 font-semibold">Other cities</h2>
            <div className="flex items-center justify-between gap-4 rounded-lg border border-slate-200 bg-slate-50 p-4">
              <div>
                <h3 className="text-lg font-semibold">Adama</h3>
                <p className="text-sm text-slate-600">Sunny · Humidity 42%</p>
                <p className="text-[13px] tabular-nums text-slate-500">H: 29° · L: 16°</p>
              </div>
              <div className="flex items-center gap-3">
                <Sun size={24} aria-hidden="true" className="text-blue-600" />
                <span className="text-[28px] font-semibold tabular-nums text-blue-600">27°C</span>
              </div>
            </div>
          </section>
        </main>
      </div>
    </div>
  );
}
