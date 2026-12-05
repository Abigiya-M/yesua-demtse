import { useId } from "react";

// A thin woven band inspired by the tilet trim on Ethiopian dresses, echoing the illustrations.
// Decorative only, so it is hidden from screen readers.
export default function TiletBorder({ className = "" }: { className?: string }) {
  const id = useId();

  return (
    <svg aria-hidden="true" width="100%" height="14" className={`block ${className}`}>
      <defs>
        <pattern id={id} width="28" height="14" patternUnits="userSpaceOnUse">
          <rect width="28" height="14" fill="#d9a441" />
          <path d="M14 1.5 20 7 14 12.5 8 7Z" fill="#a8321f" />
          <path d="M14 5 16 7 14 9 12 7Z" fill="#f2e8d6" />
          <path d="M0 3.5 3.5 7 0 10.5ZM28 3.5 24.5 7 28 10.5Z" fill="#2f6b3f" />
          <rect width="28" height="1.5" fill="#8a5a1c" />
          <rect y="12.5" width="28" height="1.5" fill="#8a5a1c" />
        </pattern>
      </defs>
      <rect width="100%" height="14" fill={`url(#${id})`} />
    </svg>
  );
}
