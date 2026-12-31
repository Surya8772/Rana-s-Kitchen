import { useRef, useEffect, useState } from "react";
import { motion, AnimatePresence } from "framer-motion";

type HoldToConfirmProps = {
  label: string;
  onConfirm: () => void;
  holdDuration?: number; // ms
  className?: string;
  style?: React.CSSProperties;
  disabled?: boolean;
};

/**
 * HoldToConfirm – long-press a destructive action button for `holdDuration` ms
 * to confirm it.  Shows a circular SVG progress ring while held.
 * Releases cleanly if the pointer/touch lifts early.
 */
export function HoldToConfirm({
  label,
  onConfirm,
  holdDuration = 700,
  className,
  style,
  disabled,
}: HoldToConfirmProps) {
  const [progress, setProgress] = useState(0); // 0–1
  const [holding, setHolding] = useState(false);
  const startRef = useRef<number | null>(null);
  const rafRef = useRef<number | null>(null);

  const prefersReduced =
    typeof window !== "undefined" &&
    typeof window.matchMedia === "function" &&
    window.matchMedia("(prefers-reduced-motion: reduce)").matches;

  function tick() {
    if (startRef.current === null) return;
    const elapsed = Date.now() - startRef.current;
    const p = Math.min(elapsed / holdDuration, 1);
    setProgress(p);
    if (p < 1) {
      rafRef.current = requestAnimationFrame(tick);
    } else {
      cancel();
      onConfirm();
    }
  }

  function start() {
    if (disabled) return;
    if (prefersReduced) {
      onConfirm();
      return;
    }
    startRef.current = Date.now();
    setHolding(true);
    setProgress(0);
    rafRef.current = requestAnimationFrame(tick);
  }

  function cancel() {
    if (rafRef.current !== null) cancelAnimationFrame(rafRef.current);
    rafRef.current = null;
    startRef.current = null;
    setHolding(false);
    setProgress(0);
  }

  useEffect(() => () => { if (rafRef.current) cancelAnimationFrame(rafRef.current); }, []);

  const radius = 14;
  const circumference = 2 * Math.PI * radius;
  const dash = circumference * progress;

  return (
    <button
      type="button"
      className={className ?? "btn"}
      style={{ position: "relative", overflow: "hidden", userSelect: "none", ...style }}
      disabled={disabled}
      aria-label={`Hold to ${label}`}
      onMouseDown={start}
      onMouseUp={cancel}
      onMouseLeave={cancel}
      onTouchStart={(e) => { e.preventDefault(); start(); }}
      onTouchEnd={cancel}
      onTouchCancel={cancel}
    >
      <AnimatePresence>
        {holding && (
          <motion.span
            initial={{ opacity: 0 }}
            animate={{ opacity: 1 }}
            exit={{ opacity: 0 }}
            style={{ position: "absolute", inset: 0, display: "flex", alignItems: "center", justifyContent: "center", pointerEvents: "none" }}
          >
            <svg width={34} height={34} viewBox="0 0 34 34" aria-hidden="true">
              <circle cx={17} cy={17} r={radius} fill="none" stroke="currentColor" strokeOpacity={0.2} strokeWidth={3} />
              <circle
                cx={17} cy={17} r={radius}
                fill="none"
                stroke="currentColor"
                strokeWidth={3}
                strokeDasharray={`${dash} ${circumference}`}
                strokeLinecap="round"
                transform="rotate(-90 17 17)"
              />
            </svg>
          </motion.span>
        )}
      </AnimatePresence>
      <span style={{ opacity: holding ? 0.4 : 1, transition: "opacity 0.1s" }}>{label}</span>
    </button>
  );
}
