import React, { useRef, useState } from "react";
import { AnimatePresence, motion } from "framer-motion";

type OriginAwareMenuProps = {
  trigger: React.ReactNode;
  children: React.ReactNode;
  align?: "left" | "right";
};

/**
 * OriginAwareMenu – opens a dropdown that scales in from the click/tap origin.
 * The transform-origin is set to the exact pointer position relative to the
 * trigger element, so the menu appears to sprout from the finger/cursor.
 */
export function OriginAwareMenu({ trigger, children, align = "right" }: OriginAwareMenuProps) {
  const triggerRef = useRef<HTMLDivElement>(null);
  const [open, setOpen] = useState(false);
  const [origin, setOrigin] = useState("top right");

  function handleOpen(e: React.MouseEvent | React.TouchEvent) {
    const rect = triggerRef.current?.getBoundingClientRect();
    if (rect) {
      const clientX = "clientX" in e ? e.clientX : e.touches[0].clientX;
      const clientY = "clientY" in e ? e.clientY : e.touches[0].clientY;
      const ox = clientX - rect.left;
      const oy = clientY - rect.top;
      setOrigin(`${oy}px ${ox}px`);
    }
    setOpen(true);
  }

  return (
    <div style={{ position: "relative", display: "inline-block" }}>
      <div
        ref={triggerRef}
        onClick={handleOpen}
        onTouchEnd={(e) => { e.preventDefault(); handleOpen(e); }}
        style={{ display: "inline-flex", cursor: "pointer" }}
      >
        {trigger}
      </div>
      <AnimatePresence>
        {open && (
          <>
            <div
              style={{ position: "fixed", inset: 0, zIndex: 50 }}
              onClick={() => setOpen(false)}
            />
            <motion.div
              initial={{ opacity: 0, scale: 0.6 }}
              animate={{ opacity: 1, scale: 1 }}
              exit={{ opacity: 0, scale: 0.6 }}
              transition={{ type: "spring", stiffness: 440, damping: 28 }}
              style={{
                position: "absolute",
                top: "calc(100% + 6px)",
                ...(align === "right" ? { right: 0 } : { left: 0 }),
                zIndex: 51,
                transformOrigin: origin,
                backgroundColor: "var(--surface)",
                border: "1px solid var(--border)",
                borderRadius: "var(--radius)",
                boxShadow: "0 4px 20px rgba(42,31,23,0.14)",
                minWidth: 180,
                overflow: "hidden",
              }}
              onClick={() => setOpen(false)}
            >
              {children}
            </motion.div>
          </>
        )}
      </AnimatePresence>
    </div>
  );
}

/** Convenience styled item for inside OriginAwareMenu */
export function MenuAction({
  onClick,
  children,
}: {
  onClick?: () => void;
  children: React.ReactNode;
}) {
  return (
    <button
      type="button"
      onClick={onClick}
      style={{
        display: "block",
        width: "100%",
        padding: "12px 16px",
        textAlign: "left",
        background: "none",
        border: "none",
        cursor: "pointer",
        fontSize: 14,
        color: "var(--ink)",
      }}
      onMouseEnter={(e) => ((e.currentTarget as HTMLButtonElement).style.backgroundColor = "var(--surface-muted)")}
      onMouseLeave={(e) => ((e.currentTarget as HTMLButtonElement).style.backgroundColor = "transparent")}
    >
      {children}
    </button>
  );
}
