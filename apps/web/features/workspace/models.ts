export type Profile = {
  id: string;
  name: string;
  os_type: string;
  tags: string[];
  browser_status: string;
  current_session_id: string | null;
  proxy_id: string | null;
  last_launched_at: string | null;
  locale: string | null;
  timezone: string | null;
  engine: string;
};

export type Proxy = {
  id: string;
  name: string;
  protocol: string;
  host: string;
  port: number;
  username: string | null;
  user_id: string | null;
  has_password: boolean;
};

export type ProxyCheck = {
  ok: boolean;
  exit_ip: string | null;
  latency_ms: number;
  error_code: string | null;
  geo_status: string;
  geo: { country_code: string | null; timezone: string | null; latitude: number | null; longitude: number | null; source: string } | null;
};

export const primary = "inline-flex min-h-10 items-center justify-center gap-2 rounded-lg bg-blue-600 px-4 text-sm font-medium text-white hover:bg-blue-700 disabled:opacity-50";
export const secondary = "inline-flex min-h-10 items-center justify-center gap-2 rounded-lg bg-slate-100 px-3 text-sm font-medium text-slate-800 hover:bg-slate-200/75 disabled:opacity-50";
