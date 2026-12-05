"use client";

import Link from "next/link";
import { useEffect, useRef, useState } from "react";
import {
  ArrowLeft,
  ArrowRight,
  HandHeart,
  House,
  Pause,
  Phone,
  Play,
  Scale,
  UsersRound,
  type LucideIcon,
} from "lucide-react";
import { useLanguage, type TextKey } from "@/i18n/LanguageProvider";

// The five actions of the Start screen (PDR 12.1), in the PDR order. Each card has its own colour,
// all taken from the site palette: terracotta, antique gold, espresso, dusty rose and deep wine.
const ITEMS: { href: string; icon: LucideIcon; title: TextKey; text: TextKey; color: string }[] = [
  { href: "/help", icon: Phone, title: "help_1_title", text: "help_1_text", color: "from-[#c2523d] to-primary" },
  { href: "/rights", icon: Scale, title: "help_2_title", text: "help_2_text", color: "from-[#a37c35] to-[#6e5220]" },
  { href: "/shelter", icon: House, title: "help_3_title", text: "help_3_text", color: "from-[#4d322a] to-[#2a1c18]" },
  { href: "/volunteer", icon: HandHeart, title: "help_4_title", text: "help_4_text", color: "from-[#b9735f] to-[#8a4b3b]" },
  { href: "/chat", icon: UsersRound, title: "help_5_title", text: "help_5_text", color: "from-[#7f2b1f] to-[#4a150c]" },
];

const COPIES = 3; // the set is repeated so the row never runs out, even on very wide screens
const CARDS = Array.from({ length: ITEMS.length * COPIES }, (_, i) => ({ ...ITEMS[i % ITEMS.length], n: i % ITEMS.length, copy: i >= ITEMS.length }));
const SPEED = 38; // pixels per second, left to right

// "How we can help" as a curved carousel: cards sit on an arc, larger and turned inward at the edges,
// and drift slowly from left to right. It stops while pointed at, focused, dragged or paused,
// and it does not move by itself for people who ask their device for less motion.
export default function HelpList() {
  const { t } = useLanguage();
  const stage = useRef<HTMLDivElement>(null);
  const cardEls = useRef<(HTMLAnchorElement | null)[]>([]);
  const motion = useRef({ offset: 0, target: null as number | null, hover: false, drag: false, dragMoved: 0, lastX: 0, visible: true, step: 300, total: 1 });
  const [ready, setReady] = useState(false);
  const [paused, setPaused] = useState(false);
  const pausedRef = useRef(false);
  pausedRef.current = paused;

  useEffect(() => {
    const el = stage.current;
    if (!el) return;
    const reduce = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
    if (reduce) setPaused(true);
    setReady(true);

    let raf = 0;
    let last = performance.now();
    const frame = (now: number) => {
      const dt = Math.min(64, now - last);
      last = now;
      const m = motion.current;
      const width = el.clientWidth;
      const small = width < 640;
      const cardW = small ? 210 : Math.round(Math.max(220, Math.min(260, width / 5.6))); // small cards, so more of them show and the arc is easy to see
      m.step = Math.round(cardW * (small ? 0.9 : 0.86)); // a little closer than a card width: the middle cards are drawn smaller, so they still stand clear of each other
      m.total = m.step * CARDS.length;

      if (m.target !== null) {
        const gap = m.target - m.offset;
        m.offset += gap * Math.min(1, dt / 160);
        if (Math.abs(gap) < 0.5) {
          m.offset = m.target;
          m.target = null;
        }
      } else if (!pausedRef.current && !m.hover && !m.drag && m.visible) {
        m.offset += (SPEED * dt) / 1000;
      }

      const half = width / 2;
      cardEls.current.forEach((card, i) => {
        if (!card) return;
        const x = ((((i * m.step + m.offset) % m.total) + m.total) % m.total) - m.total / 2;
        const n = Math.max(-1.25, Math.min(1.25, x / half)); // -1 at the left edge, 0 in the middle, 1 at the right edge
        const edge = Math.abs(n);
        card.style.width = `${cardW}px`;
        card.style.marginLeft = `${-cardW / 2}px`;
        // Edge cards turn and grow only a little, and are pushed slightly outward, so no card ever covers its neighbour.
        const spread = x * (1 + 0.1 * edge * edge);
        card.style.transform = `translate3d(${spread.toFixed(1)}px, 0, 0) rotateY(${(-n * (small ? 20 : 26)).toFixed(2)}deg) scale(${(0.76 + 0.16 * edge * edge).toFixed(3)})`;
        card.style.zIndex = String(Math.round(edge * 100));
      });
      raf = requestAnimationFrame(frame);
    };
    raf = requestAnimationFrame(frame);

    const watcher = new IntersectionObserver(([entry]) => (motion.current.visible = entry.isIntersecting));
    watcher.observe(el);
    return () => {
      cancelAnimationFrame(raf);
      watcher.disconnect();
    };
  }, []);

  // Slide by one card. dir = 1 moves the row to the right, -1 to the left.
  const nudge = (dir: 1 | -1) => {
    const m = motion.current;
    const from = m.target ?? m.offset;
    m.target = Math.round(from / m.step) * m.step + dir * m.step;
  };

  // Bring a card to the middle (used when it gets keyboard focus).
  const centre = (index: number) => {
    const m = motion.current;
    const wanted = m.total / 2 - index * m.step;
    m.target = wanted + Math.round((m.offset - wanted) / m.total) * m.total;
  };

  const round = "flex h-11 w-11 items-center justify-center rounded-full border border-line bg-surface-card text-ink shadow-sm transition-all duration-200 hover:-translate-y-0.5 hover:border-primary hover:text-primary active:scale-95";

  return (
    <section id="help" className="overflow-clip bg-surface-card pt-12 pb-16 lg:pt-14 lg:pb-20">
      <div className="reveal mx-auto flex max-w-3xl flex-col items-center gap-3 px-4 text-center">
        <span className="text-[11px] font-semibold uppercase tracking-[0.11em] text-primary">{t("help_eyebrow")}</span>
        <h2 className="font-headline text-[2rem] font-semibold leading-[1.12] tracking-tight text-balance text-ink lg:text-5xl">{t("help_title")}</h2>
        <p className="text-ink-soft">{t("help_hint")}</p>
      </div>

      <div
        ref={stage}
        onMouseEnter={() => (motion.current.hover = true)}
        onMouseLeave={() => (motion.current.hover = false)}
        onFocusCapture={() => (motion.current.hover = true)}
        onBlurCapture={() => (motion.current.hover = false)}
        onPointerDown={(e) => {
          const m = motion.current;
          m.drag = true;
          m.dragMoved = 0;
          m.lastX = e.clientX;
          m.target = null;
        }}
        onPointerMove={(e) => {
          const m = motion.current;
          if (!m.drag) return;
          const dx = e.clientX - m.lastX;
          m.lastX = e.clientX;
          m.dragMoved += Math.abs(dx);
          m.offset += dx;
        }}
        onPointerUp={() => (motion.current.drag = false)}
        onPointerCancel={() => (motion.current.drag = false)}
        onPointerLeave={() => (motion.current.drag = false)}
        onClickCapture={(e) => {
          // A drag must not open the card it started on.
          if (motion.current.dragMoved > 8) {
            e.preventDefault();
            e.stopPropagation();
          }
        }}
        style={ready ? { perspective: "1500px" } : undefined}
        className={
          ready
            ? "relative mt-2 h-[25rem] touch-pan-y select-none lg:mt-0 lg:h-[27rem]" // the middle cards are smaller, so the stage already leaves room under the heading
            : "mt-10 flex gap-4 overflow-x-auto px-4 pb-4" // before the page is interactive: a simple row you can scroll
        }
      >
        {CARDS.map((item, i) => (
          <Link
            key={i}
            href={item.href}
            ref={(node) => {
              cardEls.current[i] = node;
            }}
            draggable={false}
            aria-hidden={item.copy ? true : undefined}
            tabIndex={item.copy ? -1 : undefined}
            onFocus={() => centre(i)}
            className={`group flex h-[21rem] shrink-0 flex-col justify-between rounded-3xl bg-linear-to-br p-5 text-on-primary shadow-[0_24px_44px_-20px_rgba(48,35,31,0.55)] ring-1 ring-on-primary/10 lg:h-[22rem] ${item.color} ${
              ready ? "absolute left-1/2 top-1/2 -mt-[10.5rem] will-change-transform lg:-mt-44" : "w-64"
            }`}
          >
            <div className="flex items-start justify-between">
              <span className="flex h-12 w-12 items-center justify-center rounded-full bg-on-primary/15 ring-1 ring-on-primary/25 transition-transform duration-300 group-hover:scale-110 group-hover:rotate-[-8deg]">
                <item.icon size={20} aria-hidden="true" />
              </span>
              <span aria-hidden="true" className="font-headline text-3xl font-semibold text-on-primary/45 tabular-nums">
                {String(item.n + 1).padStart(2, "0")}
              </span>
            </div>
            <div className="flex flex-col gap-3">
              <h3 className="font-headline text-2xl font-semibold leading-[1.1]">{t(item.title)}</h3>
              <p className="text-sm leading-snug text-on-primary/85">{t(item.text)}</p>
              <span className="mt-1 inline-flex w-fit items-center gap-2 rounded-full bg-on-primary/15 px-4 py-2 text-sm font-semibold ring-1 ring-on-primary/25 transition-colors duration-200 group-hover:bg-on-primary group-hover:text-primary">
                {t("open")}
                <ArrowRight size={16} aria-hidden="true" className="transition-transform duration-200 group-hover:translate-x-1" />
              </span>
            </div>
          </Link>
        ))}
      </div>

      {ready && (
        <div className="mt-2 flex items-center justify-center gap-3">
          <button type="button" aria-label={t("carousel_prev")} onClick={() => nudge(1)} className={round}>
            <ArrowLeft size={20} aria-hidden="true" />
          </button>
          <button
            type="button"
            aria-label={t(paused ? "carousel_play" : "carousel_pause")}
            aria-pressed={paused}
            onClick={() => setPaused((p) => !p)}
            className={round}
          >
            {paused ? <Play size={20} aria-hidden="true" /> : <Pause size={20} aria-hidden="true" />}
          </button>
          <button type="button" aria-label={t("carousel_next")} onClick={() => nudge(-1)} className={round}>
            <ArrowRight size={20} aria-hidden="true" />
          </button>
        </div>
      )}
    </section>
  );
}
