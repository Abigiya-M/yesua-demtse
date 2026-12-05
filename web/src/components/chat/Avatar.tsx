import { UserRound } from "lucide-react";
import Logo from "@/components/landing/Logo";

// The assistant's avatar: the brand mark on terracotta.
export function BotAvatar({ size = "h-9 w-9" }: { size?: string }) {
  return (
    <span aria-hidden="true" className={`flex shrink-0 items-center justify-center rounded-full bg-primary text-on-primary shadow-sm ${size}`}>
      <Logo size={20} />
    </span>
  );
}

// Her avatar: a plain, neutral figure. It never shows a name, a photo or an initial.
export function UserAvatar() {
  return (
    <span aria-hidden="true" className="flex h-9 w-9 shrink-0 items-center justify-center rounded-full border border-line bg-cream text-ink-soft">
      <UserRound size={20} />
    </span>
  );
}
