/** Displays a browser state consistently in the table and mobile cards. */
export function BrowserStatus({ status }: { status: string }) {
  const appearance = {
    running: "bg-emerald-50 text-emerald-800",
    starting: "bg-blue-50 text-blue-800",
    stopping: "bg-amber-50 text-amber-800",
    failed: "bg-red-50 text-red-800",
    interrupted: "bg-red-50 text-red-800",
  }[status] ?? "bg-slate-100 text-slate-700";

  return (
    <span className={`inline-flex items-center gap-1.5 whitespace-nowrap rounded-full px-2.5 py-1 text-xs font-medium capitalize ${appearance}`}>
      <span className="size-1.5 rounded-full bg-current" aria-hidden="true" />
      {status}
    </span>
  );
}
