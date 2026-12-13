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
