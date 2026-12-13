import { LoadingState, Placeholder } from "../../features/shared/ui/page-skeletons";

/** Matches the two-column sign-in layout while the page loads. */
export default function LoginLoading() {
  return (
    <LoadingState label="Loading sign-in">
      <div className="relative grid min-h-dvh grid-rows-[auto_1fr] lg:grid-cols-[minmax(0,0.95fr)_minmax(0,1.05fr)] lg:grid-rows-1 lg:gap-4 lg:p-4">
        <div className="px-6 pt-7 sm:px-10 lg:absolute lg:left-4 lg:top-4 lg:px-10 lg:pt-10">
          <Placeholder className="h-6 w-28" />
        </div>
        <div className="hidden items-end rounded-[2rem] border border-slate-200 p-10 lg:flex">
          <Placeholder className="h-24 w-2/3" />
        </div>
        <div className="grid place-items-center px-6 pt-10 pb-24 sm:px-10 lg:py-12">
          <div className="w-full max-w-96 space-y-5">
            <Placeholder className="h-8 w-32" />
            <Placeholder className="h-11 w-full" />
            <Placeholder className="h-11 w-full" />
            <Placeholder className="h-11 w-full" />
          </div>
        </div>
      </div>
    </LoadingState>
  );
}
