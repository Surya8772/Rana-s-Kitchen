import { describe, expect, it } from "vitest";
import { newIdempotencyKey } from "./idempotency";

describe("newIdempotencyKey", () => {
  it("returns a different key each call", () => {
    const keys = new Set(Array.from({ length: 50 }, () => newIdempotencyKey()));
    expect(keys.size).toBe(50);
  });

  it("fits the server limit and stays URL-safe", () => {
    for (let i = 0; i < 20; i += 1) {
      const key = newIdempotencyKey();
      expect(key.length).toBeGreaterThan(8);
      expect(key.length).toBeLessThanOrEqual(64);
      expect(key).toMatch(/^[A-Za-z0-9-]+$/);
    }
  });
});
