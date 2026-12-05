import SurvivorShell from "@/components/SurvivorShell";

// Every survivor page gets the safety bar (emergency numbers and Quick exit, PDR FR-12),
// or the weather cover when disguised mode is on (PDR FR-13).
export default function SurvivorLayout({ children }: { children: React.ReactNode }) {
  return <SurvivorShell>{children}</SurvivorShell>;
}
