/**
 * useHaptic – wraps navigator.vibrate with feature detection.
 * No-ops on unsupported platforms (desktop, Safari iOS).
 */
export function useHaptic() {
  return (pattern: number | number[] = 10) => {
    if (typeof navigator !== "undefined" && typeof navigator.vibrate === "function") {
      navigator.vibrate(pattern);
    }
  };
}
