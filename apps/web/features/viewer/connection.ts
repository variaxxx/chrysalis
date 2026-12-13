export type ViewerConnection = {
  status: string;
  hasStream: boolean;
  connectionUrl: string | null;
};

/** Separates the short-lived VNC ticket from the loopback WebSocket URL. */
export function decodeConnection(address: string) {
  const url = new URL(address);
  const ticket = url.hash.slice(1);
  if (!["ws:", "wss:"].includes(url.protocol)
    || !["localhost", "127.0.0.1", "[::1]"].includes(url.hostname)
    || url.username || url.password || url.search
    || !/^[A-Za-z0-9_-]+\.[A-Za-z0-9_-]+\.[A-Za-z0-9_-]+$/.test(ticket)) {
    throw new Error("Invalid browser stream address");
  }
  url.hash = "";
  return { url: url.href, protocols: ["binary", `chrysalis.${ticket}`] };
}
