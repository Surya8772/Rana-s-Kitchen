/** Key that makes order placement idempotent on the server (max 64 chars). */
export function newIdempotencyKey(): string {
  if (typeof crypto !== "undefined" && typeof crypto.randomUUID === "function") {
    return crypto.randomUUID();
  }
  // crypto.randomUUID needs a secure context; phone testing over LAN http is not one.
  return `${Date.now().toString(36)}-${Math.random().toString(36).slice(2, 12)}`;
}
