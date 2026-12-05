import { Speech } from "lucide-react";

// Brand mark: a person speaking. "Yesua Demtse" means "her voice".
export default function Logo({ className = "", size = 28 }: { className?: string; size?: number }) {
  return <Speech size={size} strokeWidth={1.75} aria-hidden="true" className={`shrink-0 ${className}`} />;
}
