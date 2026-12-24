export type ViewerConnection = {
  status: string;
  sessionId?: string;
  hasStream: boolean;
  connectionUrl: string | null;
};

/** Reads the VNC ticket from a loopback or same-site WebSocket URL. */
export function decodeConnection(address: string) {
  const url = new URL(address);
  const ticket = url.hash.slice(1);
  const loopback = ["localhost", "127.0.0.1", "[::1]"].includes(url.hostname);
  const sameSite = window.location.protocol === "https:"
    && url.protocol === "wss:"
    && url.host === window.location.host;
  if (!["ws:", "wss:"].includes(url.protocol)
    || (!loopback && !sameSite)
    || url.username || url.password || url.search
    || !/^[A-Za-z0-9_-]+\.[A-Za-z0-9_-]+\.[A-Za-z0-9_-]+$/.test(ticket)) {
    throw new Error("Invalid browser stream address");
  }
  url.hash = "";
  return { url: url.href, protocols: ["binary", `chrysalis.${ticket}`] };
}
