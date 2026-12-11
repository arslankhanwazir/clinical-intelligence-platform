"use client";

import { useEffect, useRef } from "react";
import { useRouter } from "next/navigation";
import { useSessionAuth } from "@/lib/session-context";

export default function OidcCallbackPage() {
  const router = useRouter();
  const { completeOidcCallback } = useSessionAuth();
  const started = useRef(false);

  useEffect(() => {
    if (started.current) return;
    started.current = true;
    void completeOidcCallback().finally(() => router.replace("/"));
  }, [completeOidcCallback, router]);

  return (
    <main className="mx-auto flex min-h-[50vh] max-w-xl items-center justify-center p-6">
      <section className="glass-panel w-full p-6 text-center" aria-live="polite">
        <h1 className="text-base font-bold text-ink">Completing organization sign-in</h1>
        <p className="mt-2 text-sm text-muted">
          Validating the identity response and preparing your authorized tenant session.
        </p>
      </section>
    </main>
  );
}
