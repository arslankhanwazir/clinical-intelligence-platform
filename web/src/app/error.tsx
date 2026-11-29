"use client";

import { useEffect } from "react";
import { AlertTriangle, RefreshCw } from "lucide-react";

export default function ErrorPage({
  error,
  reset
}: {
  error: Error & { digest?: string };
  reset: () => void;
}) {
  useEffect(() => {
    // Do not send error content or patient-context values to third-party telemetry.
    console.error("Workspace route failed", error.digest ?? "no-digest");
  }, [error.digest]);

  return (
    <div className="mx-auto flex min-h-[48vh] max-w-lg flex-col items-center justify-center text-center">
      <div className="grid h-14 w-14 place-items-center rounded-2xl bg-[#fff7e9] text-caution"><AlertTriangle size={22} /></div>
      <h1 className="mt-4 text-xl font-extrabold text-ink">This workspace could not be loaded</h1>
      <p className="mt-2 text-xs text-muted">No changes were submitted. Check the connection and retry.</p>
      <button className="button button-primary mt-5" onClick={() => reset()}><RefreshCw size={14} /> Try again</button>
    </div>
  );
}
