import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: {
    default: "NORTHSTAR | Clinical intelligence",
    template: "%s | NORTHSTAR",
  },
  description:
    "A synthetic-only clinical intelligence engineering demonstrator with evidence provenance and clinician review gates.",
  robots: { index: false, follow: false },
};

export default function RootLayout({ children }: Readonly<{ children: React.ReactNode }>) {
  return (
    <html lang="en">
      <body>{children}</body>
    </html>
  );
}
