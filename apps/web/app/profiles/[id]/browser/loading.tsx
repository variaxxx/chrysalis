import { LoadingState, Placeholder } from "../../../../features/shared/ui/page-skeletons";

/** Keeps the viewer toolbar and canvas in place while the profile loads. */
export default function BrowserLoading() {
  return (
    <LoadingState label="Loading browser viewer">
      <div className="mx-[calc((100%_-_100dvw)/2)] flex h-dvh w-dvw flex-col bg-slate-950">
        <div className="flex flex-wrap items-center justify-between gap-3 bg-white px-4 py-3 sm:px-6">
          <div className="flex items-center gap-3">
            <Placeholder className="h-10 w-28" />
            <div className="space-y-2">
              <Placeholder className="h-4 w-24" />
              <Placeholder className="h-3 w-20" />
            </div>
          </div>
          <Placeholder className="h-10 w-24" />
        </div>
        <div className="grid flex-1 place-items-center">
          <div className="h-8 w-40 rounded-lg bg-slate-800" />
        </div>
      </div>
    </LoadingState>
  );
}
