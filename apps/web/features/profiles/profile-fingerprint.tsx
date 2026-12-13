import { ResetFingerprintButton } from "./reset-fingerprint-button";

type FingerprintValue = string | number | string[] | null;
export type FingerprintSummary = Record<string, FingerprintValue>;

const groups = [
  { title: "System and browser", fields: [
    ["Operating system", "os"], ["Platform", "platform"], ["Architecture", "os_cpu"], ["User agent", "stored_user_agent"],
  ] },
  { title: "Screen and window", fields: [
    ["Screen width", "screen_width"], ["Screen height", "screen_height"], ["Available width", "available_screen_width"],
    ["Available height", "available_screen_height"], ["Color depth", "color_depth"], ["Window width", "window_width"],
    ["Window height", "window_height"], ["Viewport width", "viewport_width"], ["Viewport height", "viewport_height"],
    ["Device pixel ratio", "device_pixel_ratio"],
  ] },
  { title: "Device and graphics", fields: [
    ["Logical processors", "hardware_concurrency"], ["Device memory (GB)", "device_memory_gb"], ["Touch points", "max_touch_points"],
    ["GPU vendor", "gpu_vendor"], ["GPU renderer", "gpu_renderer"], ["WebGL", "webgl_version"], ["WebGL2", "webgl2_version"],
  ] },
  { title: "Language and time", fields: [["Languages", "languages"], ["Locale", "stored_locale"], ["Time zone", "stored_timezone"]] },
];

/** Formats optional values without hiding a valid zero. */
function displayValue(value: FingerprintValue | undefined) {
  return Array.isArray(value) ? value.join(", ") || "—" : value ?? "—";
}

/** Shows the saved fingerprint summary and its reset control. */
export function ProfileFingerprint({ fingerprint, id, disabled }: {
  fingerprint: FingerprintSummary | null; id: string; disabled: boolean;
}) {
  return (
    <div className="space-y-4">
      {disabled && <p role="status" className="rounded-xl bg-amber-50 px-4 py-3 text-sm text-amber-900">Stop the browser before resetting its fingerprint.</p>}
      <ResetFingerprintButton id={id} disabled={disabled || !fingerprint} />
      {fingerprint ? (
        <div className="grid gap-5 lg:auto-rows-fr lg:grid-cols-2">
          {groups.map(({ title, fields }) => (
            <section key={title} className="rounded-2xl bg-white p-5 sm:p-6">
              <h2 className="font-semibold">{title}</h2>
              <dl className="mt-4 grid grid-cols-2 gap-4 text-sm">
                {fields.map(([label, key]) => (
                  <div key={key} className={`min-w-0${key === "stored_user_agent" ? " col-span-2" : ""}`}>
                    <dt className="text-slate-600">{label}</dt>
                    <dd className="mt-1 break-words font-medium">{displayValue(fingerprint[key])}</dd>
                  </div>
                ))}
              </dl>
            </section>
          ))}
        </div>
      ) : <p className="rounded-2xl bg-white p-6 text-sm text-slate-600">No saved fingerprint yet.</p>}
    </div>
  );
}
