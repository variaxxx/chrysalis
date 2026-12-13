/** Shows the proxy workspace structure while its data loads. */
export default function ProxiesLoading() {
  return (
    <div role="status" className="space-y-6">
      <span className="sr-only">Loading proxies…</span>
      <div className="h-9 w-36 rounded-lg bg-slate-200 motion-safe:animate-pulse" aria-hidden="true" />
      <div className="h-48 rounded-2xl bg-white motion-safe:animate-pulse" aria-hidden="true" />
    </div>
  );
}
