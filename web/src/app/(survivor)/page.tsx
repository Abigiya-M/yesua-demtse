import SiteHeader from "@/components/landing/SiteHeader";
import Hero from "@/components/landing/Hero";
import HelpList from "@/components/landing/HelpList";
import Purpose from "@/components/landing/Purpose";
import SafetyCards from "@/components/landing/SafetyCards";
import FinalCta from "@/components/landing/FinalCta";
import SiteFooter from "@/components/landing/SiteFooter";
import TiletBorder from "@/components/landing/TiletBorder";
import BackToTop from "@/components/landing/BackToTop";

// Start (landing) page: PDR section 12.1.
export default function StartPage() {
  return (
    <>
      {/* Thin line under the safety bar that fills as the page is read */}
      <div className="scroll-progress" aria-hidden="true" />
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
      <BackToTop />
    </>
  );
}
