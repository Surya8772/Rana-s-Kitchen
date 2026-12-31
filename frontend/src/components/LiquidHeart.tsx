import { useState } from "react";
import { motion, AnimatePresence } from "framer-motion";

type LiquidHeartProps = {
  /** Controlled value */
  active?: boolean;
  onChange?: (active: boolean) => void;
  size?: number;
  className?: string;
};

/**
 * LiquidHeart – decorative heart toggle with a spring-pop and squash on tap.
 * Uses SVG fill + framer-motion spring scale.
 * Respects prefers-reduced-motion.
 */
export function LiquidHeart({ active, onChange, size = 28, className }: LiquidHeartProps) {
  const [localActive, setLocalActive] = useState(false);
  const isActive = active !== undefined ? active : localActive;

  const prefersReduced =
    typeof window !== "undefined" &&
    typeof window.matchMedia === "function" &&
    window.matchMedia("(prefers-reduced-motion: reduce)").matches;

  function toggle() {
    const next = !isActive;
    if (active === undefined) setLocalActive(next);
    if (onChange) onChange(next);
  }

  return (
    <motion.button
      type="button"
      aria-label={isActive ? "Remove from favourites" : "Add to favourites"}
      aria-pressed={isActive}
      className={className}
      onClick={(e) => { e.stopPropagation(); toggle(); }}
      whileTap={prefersReduced ? {} : { scale: 0.7 }}
      style={{
        background: "none",
        border: "none",
        cursor: "pointer",
        padding: 4,
        display: "inline-flex",
        alignItems: "center",
        justifyContent: "center",
      }}
    >
      <AnimatePresence mode="wait">
        <motion.svg
          key={String(isActive)}
          initial={prefersReduced ? {} : { scale: isActive ? 0.5 : 1.3, opacity: 0 }}
          animate={{ scale: 1, opacity: 1 }}
          exit={{ scale: 0.6, opacity: 0 }}
          transition={{ type: "spring", stiffness: 540, damping: 22 }}
          width={size}
          height={size}
          viewBox="0 0 24 24"
          fill={isActive ? "#B5542F" : "none"}
          stroke={isActive ? "#B5542F" : "var(--ink-weak)"}
          strokeWidth={2}
          strokeLinecap="round"
          strokeLinejoin="round"
          aria-hidden="true"
        >
          <path d="M20.84 4.61a5.5 5.5 0 0 0-7.78 0L12 5.67l-1.06-1.06a5.5 5.5 0 0 0-7.78 7.78l1.06 1.06L12 21.23l7.78-7.78 1.06-1.06a5.5 5.5 0 0 0 0-7.78z" />
        </motion.svg>
      </AnimatePresence>
    </motion.button>
  );
}
