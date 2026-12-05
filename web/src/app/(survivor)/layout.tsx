import SafetyBar from "@/components/SafetyBar";

// Every survivor page gets the safety bar: emergency numbers and Quick exit (PDR FR-12).
export default function SurvivorLayout({ children }: { children: React.ReactNode }) {
  return (
    <>
      <SafetyBar />
      <div className="pt-12">{children}</div>
    </>
  );
}
