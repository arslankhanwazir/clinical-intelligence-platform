export default function Loading() {
  return (
    <div className="space-y-5" role="status" aria-live="polite" aria-label="Loading workspace">
      <div className="h-3 w-28 animate-pulse rounded bg-slate-200" />
      <div className="h-8 w-64 animate-pulse rounded bg-slate-200" />
      <div className="h-4 w-96 max-w-full animate-pulse rounded bg-slate-200" />
      <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-4">
        {Array.from({ length: 4 }).map((_, index) => <div key={index} className="panel h-32 animate-pulse bg-slate-50" />)}
      </div>
      <span className="sr-only">Loading synthetic workspace.</span>
    </div>
  );
}
