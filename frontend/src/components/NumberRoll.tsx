import React, { useEffect, useRef, useState } from "react";
import { animate } from "framer-motion";

type NumberRollProps = {
  value: number;
  /** Number of decimal places to preserve during animation (default 0) */
  decimals?: number;
  /** Format function; defaults to plain string */
  format?: (n: number) => string;
  className?: string;
  style?: React.CSSProperties;
};

/**
 * NumberRoll – animates a number counting up or down when `value` changes.
 * Falls back to static text when prefers-reduced-motion is set.
 */
export function NumberRoll({ value, decimals = 0, format, className, style }: NumberRollProps) {
  const ref = useRef<HTMLSpanElement>(null);
  const [displayed, setDisplayed] = useState(value);

  const prefersReduced =
    typeof window !== "undefined" &&
    typeof window.matchMedia === "function" &&
    window.matchMedia("(prefers-reduced-motion: reduce)").matches;

  useEffect(() => {
    if (prefersReduced || !ref.current) {
      setDisplayed(value);
      return;
    }
    const factor = 10 ** decimals;
    const controls = animate(displayed, value, {
      duration: 0.35,
      ease: "easeOut",
      onUpdate(latest) {
        setDisplayed(Math.round(latest * factor) / factor);
      },
    });
    return () => controls.stop();
    // We intentionally exclude `displayed` from deps — it's the previous value used as the start
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [value, decimals, prefersReduced]);

  const text = format ? format(displayed) : String(displayed);
  return (
    <span ref={ref} className={className} style={style} aria-live="polite" aria-atomic="true">
      {text}
    </span>
  );
}
