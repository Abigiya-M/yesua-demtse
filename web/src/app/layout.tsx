import type { Metadata } from "next";
import "./globals.css";

// Neutral title on purpose: must not reveal the app on a shared phone (PDR NFR-09).
export const metadata: Metadata = {
  title: "Daily notes",
  robots: { index: false, follow: false },
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en">
      <body>{children}</body>
    </html>
  );
}
