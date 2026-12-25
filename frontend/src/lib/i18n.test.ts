import { describe, it, expect } from "vitest";
import { TRANSLATIONS } from "./i18n";

describe("i18n translations", () => {
  it("has matching keys for en and hi without empty values", () => {
    const enKeys = Object.keys(TRANSLATIONS.en).sort();
    const hiKeys = Object.keys(TRANSLATIONS.hi).sort();
    expect(hiKeys).toEqual(enKeys);
    for (const k of enKeys) {
      expect(TRANSLATIONS.en[k as keyof typeof TRANSLATIONS.en].length).toBeGreaterThan(0);
      expect(TRANSLATIONS.hi[k as keyof typeof TRANSLATIONS.hi].length).toBeGreaterThan(0);
    }
  });
});
