import Link from "next/link";
import { LockKeyhole } from "lucide-react";

export default function Forbidden() {
  return (
    <div className="mx-auto flex min-h-[48vh] max-w-lg flex-col items-center justify-center text-center">
      <div className="grid h-14 w-14 place-items-center rounded-2xl bg-[#fff0f1] text-critical"><LockKeyhole size={22} /></div>
      <h1 className="mt-4 text-xl font-extrabold text-ink">Access is not permitted</h1>
      <p className="mt-2 text-xs leading-relaxed text-muted">The backend must confirm tenant membership and role. This demo page does not grant access.</p>
      <Link href="/" className="button button-secondary mt-5">Return to workspace</Link>
    </div>
  );
}
