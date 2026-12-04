import Link from "next/link";
import { ArrowLeft, FileSearch } from "lucide-react";

export default function NotFound() {
  return (
    <div className="mx-auto flex min-h-[55vh] max-w-lg flex-col items-center justify-center text-center">
      <div className="grid h-14 w-14 place-items-center rounded-2xl bg-[#eff4ff] text-accent"><FileSearch size={23} /></div>
      <div className="mt-5 text-[10px] font-extrabold uppercase tracking-[.16em] text-muted">404 · not found</div>
      <h1 className="mt-2 text-2xl font-extrabold tracking-tight text-ink">This demo record does not exist</h1>
      <p className="mt-2 text-xs leading-relaxed text-muted">Check the synthetic ID or return to the workspace.</p>
      <Link href="/" className="button button-primary mt-5"><ArrowLeft size={14} /> Back to command center</Link>
    </div>
  );
}
