import { useState } from "react";
import { motion } from "framer-motion";

type ToggleSquashProps = {
  checked: boolean;
  onChange: (checked: boolean) => void;
  label?: string;
  id?: string;
};

/**
 * ToggleSquash – a toggle switch with a squash-and-stretch spring.
 * On toggle: the knob compresses horizontally then springs back.
 * Respects prefers-reduced-motion.
 */
export function ToggleSquash({ checked, onChange, label, id }: ToggleSquashProps) {
  const prefersReduced =
    typeof window !== "undefined" &&
    typeof window.matchMedia === "function" &&
    window.matchMedia("(prefers-reduced-motion: reduce)").matches;

  const [squashing, setSquashing] = useState(false);

  function toggle() {
    if (!prefersReduced) {
      setSquashing(true);
      setTimeout(() => setSquashing(false), 220);
    }
    onChange(!checked);
  }

  return (
    <label
      htmlFor={id}
      style={{ display: "inline-flex", alignItems: "center", gap: 8, cursor: "pointer" }}
    >
      <span
        id={id}
        role="switch"
        aria-checked={checked}
        tabIndex={0}
        onClick={toggle}
        onKeyDown={(e) => { if (e.key === "Enter" || e.key === " ") { e.preventDefault(); toggle(); } }}
        style={{
          position: "relative",
          width: 48,
          height: 28,
          borderRadius: 14,
          backgroundColor: checked ? "var(--turmeric)" : "var(--border)",
          transition: "background-color 0.2s ease",
          display: "inline-block",
          cursor: "pointer",
        }}
      >
        <motion.span
          animate={prefersReduced ? {} : {
            x: checked ? 22 : 2,
            scaleX: squashing ? 0.6 : 1,
            scaleY: squashing ? 1.4 : 1,
          }}
          transition={prefersReduced ? {} : { type: "spring", stiffness: 500, damping: 28 }}
          style={{
            position: "absolute",
            top: 4,
            left: 0,
            width: 20,
            height: 20,
            borderRadius: "50%",
            backgroundColor: "#FFFFFF",
            boxShadow: "0 1px 4px rgba(0,0,0,0.25)",
          }}
        />
      </span>
      {label && <span style={{ fontSize: 14, color: "var(--ink)", userSelect: "none" }}>{label}</span>}
    </label>
  );
}
