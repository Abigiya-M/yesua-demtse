export default function SectionHeading({
  eyebrow,
  title,
  tone = "primary",
}: {
  eyebrow: string;
  title: string;
  tone?: "primary" | "gold";
}) {
  return (
    <div className="flex max-w-2xl flex-col gap-3">
      <span
        className={`text-xs font-semibold uppercase tracking-[0.12em] ${
          tone === "gold" ? "text-gold" : "text-primary"
        }`}
      >
        {eyebrow}
      </span>
      <h2 className="font-headline text-[2rem] font-semibold leading-[1.15] text-balance text-ink lg:text-5xl">
        {title}
      </h2>
    </div>
  );
}
