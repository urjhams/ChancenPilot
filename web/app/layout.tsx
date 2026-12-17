import type { Metadata } from "next";
import { Inter, Noto_Sans_SC } from "next/font/google";
import type { ReactNode } from "react";
import "./globals.css";

const inter = Inter({ subsets: ["latin", "latin-ext"], variable: "--font-inter" });
// Chinese glyphs come in many small files, loaded only when a page uses them.
const notoSansSC = Noto_Sans_SC({ preload: false, variable: "--font-noto-sc" });

export const metadata: Metadata = {
  title: "ChancenPilot",
  description: "Opportunity Card check with cited sources",
};

export default function RootLayout({ children }: { children: ReactNode }) {
  return (
    <html lang="en" className={`${inter.variable} ${notoSansSC.variable}`}>
      <body className="bg-ground font-sans text-body text-ink antialiased">{children}</body>
    </html>
  );
}
