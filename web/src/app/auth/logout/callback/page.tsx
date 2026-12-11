"use client";

import { useEffect, useRef } from "react";
import { useRouter } from "next/navigation";
import { useSessionAuth } from "@/lib/session-context";

export default function OidcLogoutCallbackPage() {
  const router = useRouter();
  const { completeOidcSignOut } = useSessionAuth();
  const started = useRef(false);

  useEffect(() => {
    if (started.current) return;
    started.current = true;
    void completeOidcSignOut().finally(() => router.replace("/"));
  }, [completeOidcSignOut, router]);

  return (
    <main className="mx-auto flex min-h-[50vh] max-w-xl items-center justify-center p-6">
      <section className="glass-panel w-full p-6 text-center" aria-live="polite">
        <h1 className="text-base font-bold text-ink">Signing out</h1>
        <p className="mt-2 text-sm text-muted">Clearing the organization session.</p>
      </section>
    </main>
  );
}
