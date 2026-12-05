import SiteHeader from "@/components/landing/SiteHeader";
import Hero from "@/components/landing/Hero";
import HelpList from "@/components/landing/HelpList";
import Purpose from "@/components/landing/Purpose";
import SafetyCards from "@/components/landing/SafetyCards";
import HowItWorks from "@/components/landing/HowItWorks";
import FinalCta from "@/components/landing/FinalCta";
import SiteFooter from "@/components/landing/SiteFooter";

// Start (landing) page: PDR section 12.1.
export default function StartPage() {
  return (
    <>
      <SiteHeader />
      <main id="main">
        <Hero />
        <HelpList />
        <Purpose />
        <SafetyCards />
        <HowItWorks />
        <FinalCta />
      </main>
      <SiteFooter />
    </>
  );
}
