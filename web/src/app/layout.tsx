import type { Metadata } from "next";
import { AppShell } from "@/components/app-shell";
import { SessionAuthProvider } from "@/lib/session-context";
import "./globals.css";

export const metadata: Metadata = {
  title: "SYNTELIO | Clinical Intelligence Platform",
  description: "Clinician-led clinical intelligence and evidence review workspace using synthetic demonstration data."
};

export default function RootLayout({ children }: Readonly<{ children: React.ReactNode }>) {
  return (
    <html lang="en">
      <body>
        <SessionAuthProvider>
          <AppShell>{children}</AppShell>
        </SessionAuthProvider>
      </body>
    </html>
  );
}
