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
