"use client";

import { useRouter } from "next/navigation";
import { startTransition, useActionState, useState, useRef, type InputHTMLAttributes } from "react";
import { saveProxy } from "./proxy-actions";
import { ChoiceField } from "../shared/ui/form-fields";
import { primary, secondary } from "../shared/ui/button-styles";
import { type Proxy } from "./proxy-models";
import { useProxyChecks } from "./proxy-checks";
import { isSocks4, proxyProtocols, type ProxyFormErrors } from "./proxy-fields";

import { WorkspaceModal } from "../shared/ui/workspace-modal";

const protocols = proxyProtocols.map((id) => ({ id, label: id.toUpperCase() }));
const fieldClass = "mt-1 block h-11 w-full rounded-xl border border-slate-200/80 bg-slate-100 px-3 text-sm focus-visible:outline-2 focus-visible:outline-blue-600 aria-invalid:outline aria-invalid:outline-red-600";

/** Associates validation feedback and hints with a proxy input. */
function ProxyInput({ label, error, hint, name, ...props }: InputHTMLAttributes<HTMLInputElement> & {
  name: string; label: string; error?: string; hint?: string;
}) {
  const hintId = hint ? `proxy-${name}-hint` : undefined;
  const errorId = error ? `proxy-${name}-error` : undefined;
  return (
    <div className="min-w-0">
      <label className="text-sm font-medium">{label}
        <input {...props} name={name} className={fieldClass} aria-invalid={Boolean(error)}
          aria-describedby={[hintId, errorId].filter(Boolean).join(" ") || undefined} />
      </label>
      {hint && <p id={hintId} className="mt-1 text-xs text-slate-600">{hint}</p>}
      {error && <p id={errorId} role="alert" className="mt-1 text-sm text-red-700">{error}</p>}
    </div>
  );
}

/** Edits connection settings and keeps entered values when saving fails. */
export function ProxyForm({ proxy, closeHref, listHref }: { proxy?: Proxy; closeHref: string; listHref?: string }) {
  const router = useRouter();
  const { clear } = useProxyChecks();
  const [protocol, setProtocol] = useState(proxy?.protocol ?? "http");
  const [clearPassword, setClearPassword] = useState(false);
  const [errors, submit, pending] = useActionState(async (_previous: ProxyFormErrors, form: FormData) => {
    const result = await saveProxy(proxy ?? null, form);
    if ("errors" in result) return result.errors;
    if (result.changed) clear(result.id);
    router.replace(proxy && listHref ? listHref : `/proxies/${encodeURIComponent(result.id)}`);
    return {};
  }, {});
  const socks4 = isSocks4(protocol);
  const closing = useRef(false);

  /** Returns to the page underneath the dialog. */
  function close() {
    if (pending || closing.current) return;
    closing.current = true;
    router.replace(closeHref, { scroll: false });
  }

  return (
    <WorkspaceModal title={proxy ? "Edit proxy" : "Add proxy"} open busy={pending} onClose={close}>
      <form aria-busy={pending} onSubmit={(event) => {
        event.preventDefault();
        if (pending) return;
        const data = new FormData(event.currentTarget);
        startTransition(() => submit(data));
      }}>
        <fieldset disabled={pending} className="grid min-w-0 gap-x-4 gap-y-5 p-5 sm:grid-cols-2 sm:p-6">
          <div className="sm:col-span-2">
            <ProxyInput label="Name" name="name" autoFocus required maxLength={128} defaultValue={proxy?.name} error={errors.name} />
          </div>
          <div className="sm:col-span-2">
            <ChoiceField name="protocol" label="Protocol" options={protocols} value={protocol} onChange={setProtocol}
              error={errors.protocol} />
          </div>
          <ProxyInput label="Host" name="host" required defaultValue={proxy?.host} error={errors.host}
            hint="Hostname or IP address without a scheme or path." />
          <ProxyInput label="Port" name="port" type="number" min={1} max={65535} required defaultValue={proxy?.port} error={errors.port} />
          {socks4 ? (
            <ProxyInput key="user-id" label="User ID" name="user_id" defaultValue={proxy?.user_id ?? ""} error={errors.user_id} />
          ) : (
            <>
              <ProxyInput key="username" label="Username" name="username" defaultValue={proxy?.username ?? ""} error={errors.username} />
              <ProxyInput label="Password" name="password" type="password" autoComplete="new-password" disabled={clearPassword}
                error={errors.password} hint={proxy?.has_password ? "A password is saved. Enter a new value to replace it." : "A password requires a username."} />
              {proxy?.has_password && (
                <label className="flex items-center gap-2 text-sm sm:col-span-2">
                  <input type="checkbox" name="clear_password" checked={clearPassword}
                    onChange={(event) => setClearPassword(event.target.checked)} />
                  Clear saved password
                </label>
              )}
            </>
          )}
          {errors.form && <p role="alert" className="text-sm text-red-700 sm:col-span-2">{errors.form}</p>}
        </fieldset>
        <div className="flex flex-wrap justify-end gap-2 rounded-b-2xl bg-slate-50 px-5 py-4 sm:px-6">
          <button className={secondary} type="button" disabled={pending} onClick={close}>Cancel</button>
          <button className={primary} type="submit" disabled={pending}>{pending ? "Saving…" : proxy ? "Save changes" : "Add proxy"}</button>
        </div>
      </form>
    </WorkspaceModal>
  );
}
