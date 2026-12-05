import type { Metadata, Viewport } from "next";
import { Caveat, Cormorant_Garamond, Inter, Noto_Sans_Ethiopic } from "next/font/google";
import { LanguageProvider } from "@/i18n/LanguageProvider";
import "./globals.css";

// Fonts are downloaded at build time and served from our own site.
// No request goes to Google from a survivor's phone.
const cormorant = Cormorant_Garamond({
  subsets: ["latin"],
  weight: ["500", "600"],
  style: ["normal", "italic"],
  variable: "--font-cormorant",
  display: "swap",
});
// Handwriting, used for one short line in the closing section.
const caveat = Caveat({ subsets: ["latin"], weight: ["500"], variable: "--font-caveat", display: "swap", preload: false });
const inter = Inter({ subsets: ["latin"], variable: "--font-inter", display: "swap" });
const ethiopic = Noto_Sans_Ethiopic({
  subsets: ["ethiopic"],
  weight: ["400", "600"],
  variable: "--font-ethiopic",
  display: "swap",
  preload: false, // only fetched when Amharic text is on screen
});

// Neutral title on purpose: must not reveal the app on a shared phone (PDR NFR-09).
export const metadata: Metadata = {
  title: "Daily notes",
  robots: { index: false, follow: false },
};

export const viewport: Viewport = { themeColor: "#f5f0e7" };

// Runs before the first paint. If disguised mode is on, it hides the app at once so a
// reload never flashes the real page. Must stay tiny and must never throw.
const coverScript =
  "try{if(JSON.parse(localStorage.getItem('dn_prefs')||'{}').disguised===true)document.documentElement.classList.add('dn-cover')}catch(e){}";

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en" suppressHydrationWarning className={`${cormorant.variable} ${inter.variable} ${ethiopic.variable} ${caveat.variable}`}>
      <head>
        <script dangerouslySetInnerHTML={{ __html: coverScript }} />
      </head>
      <body>
        <LanguageProvider>{children}</LanguageProvider>
      </body>
    </html>
  );
}
