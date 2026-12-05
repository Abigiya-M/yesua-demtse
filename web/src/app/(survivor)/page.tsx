import SiteHeader from "@/components/landing/SiteHeader";
import Hero from "@/components/landing/Hero";
import HelpList from "@/components/landing/HelpList";
import Purpose from "@/components/landing/Purpose";
import SafetyCards from "@/components/landing/SafetyCards";
import FinalCta from "@/components/landing/FinalCta";
import SiteFooter from "@/components/landing/SiteFooter";
import TiletBorder from "@/components/landing/TiletBorder";

// Start (landing) page: PDR section 12.1.
export default function StartPage() {
  return (
    <>
      <SiteHeader />
      <main id="main">
        <Hero />
        <TiletBorder />
        <HelpList />
        <Purpose />
        <SafetyCards />
        <FinalCta />
      </main>
      <SiteFooter />
    </>
  );
}
