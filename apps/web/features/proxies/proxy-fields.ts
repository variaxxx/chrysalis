export type ProxyFormField = "name" | "protocol" | "host" | "port" | "username" | "password" | "user_id";
export type ProxyFormErrors = Partial<Record<ProxyFormField | "form", string>>;

export const proxyProtocols = ["http", "https", "socks4", "socks4a", "socks5", "socks5h"];

/** Identifies protocols that use a User ID. */
export function isSocks4(protocol: string) {
  return protocol === "socks4" || protocol === "socks4a";
}

/** Formats the endpoint with brackets around IPv6 hosts. */
export function proxyAddress(host: string, port: number) {
  return `${host.includes(":") ? `[${host}]` : host}:${port}`;
}
