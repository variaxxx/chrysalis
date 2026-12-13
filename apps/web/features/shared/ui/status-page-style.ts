/** Shares Tailwind utilities between the app page and the standalone 503 document. */
export const statusPageClasses = {
  container: "box-border grid min-h-dvh place-items-center bg-[#fff] bg-[radial-gradient(ellipse_20rem_14rem_at_50%_42%,#dbeafe_0%,transparent_100%)] px-[1.25rem] py-[clamp(2rem,7vw,5rem)] text-center text-[#0f172a]",
  content: "w-full max-w-[34rem]",
  code: "m-[0] text-[clamp(5.5rem,21vw,12rem)] leading-[.9] font-[750] tracking-[-.075em] lining-nums tabular-nums text-[#1558d6] forced-colors:text-[CanvasText]",
  title: "mt-[1.75rem] mb-[0] text-[clamp(1.5rem,5vw,2.25rem)] leading-[1.15] font-bold tracking-[-.035em] text-balance",
  description: "mx-auto mt-[.75rem] mb-[0] max-w-[32ch] text-[1rem] leading-[1.6] text-pretty text-[#475569]",
  action: "mt-[1.75rem] inline-flex box-border min-h-[2.75rem] items-center justify-center rounded-[.625rem] bg-[#0860f5] px-[1.25rem] py-[.625rem] text-[.9375rem] font-semibold text-[#fff] no-underline hover:bg-[#094bc3] focus-visible:outline-2 focus-visible:outline-offset-4 focus-visible:outline-[#0860f5] forced-colors:outline forced-colors:outline-[ButtonText]",
};

export const standaloneStatusBody = "m-[0] [font-family:system-ui,sans-serif]";
