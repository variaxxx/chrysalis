export const unavailableTitle = "Service temporarily unavailable";
export const unavailableMessage = "The browser manager is temporarily unavailable. Try again in a moment.";

/** Identifies upstream outages and connection failures. */
export function isApiUnavailable(response: Response | null) {
  return response === null || [502, 503, 504].includes(response.status);
}
