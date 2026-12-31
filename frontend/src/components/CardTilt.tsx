import React, { useCallback, useRef } from "react";
import { motion, useMotionValue, useSpring, useTransform } from "framer-motion";

type CardTiltProps = {
  children: React.ReactElement;
  className?: string;
  maxTilt?: number;
};

/**
 * CardTilt (Velocity Tilt) – tilts in response to pointer position AND
 * pointer velocity: a faster swipe produces a stronger lean that springs back.
 * Respects prefers-reduced-motion by disabling all transforms.
 */
export function CardTilt({
  children,
  className = "",
  maxTilt = 6,
}: CardTiltProps) {
  const prefersReducedMotion =
    typeof window !== "undefined" &&
    typeof window.matchMedia === "function" &&
    window.matchMedia("(prefers-reduced-motion: reduce)").matches;

  const rawX = useMotionValue(0);
  const rawY = useMotionValue(0);

  const rotateY = useSpring(useTransform(rawX, [-0.5, 0.5], [-maxTilt, maxTilt]), {
    stiffness: 400,
    damping: 30,
  });
  const rotateX = useSpring(useTransform(rawY, [-0.5, 0.5], [maxTilt, -maxTilt]), {
    stiffness: 400,
    damping: 30,
  });

  const lastPos = useRef<{ x: number; y: number; t: number } | null>(null);

  const handleMove = useCallback(
    (e: React.MouseEvent<HTMLDivElement>) => {
      if (prefersReducedMotion) return;
      const rect = (e.currentTarget as HTMLDivElement).getBoundingClientRect();
      const nx = (e.clientX - rect.left) / rect.width - 0.5;
      const ny = (e.clientY - rect.top) / rect.height - 0.5;

      // Velocity boost: fast moves amplify tilt by up to 1.6×
      const now = Date.now();
      let velocityBoost = 1;
      if (lastPos.current) {
        const dt = now - lastPos.current.t;
        if (dt > 0 && dt < 200) {
          const dx = Math.abs(nx - lastPos.current.x);
          const dy = Math.abs(ny - lastPos.current.y);
          const speed = (dx + dy) / dt * 1000; // normalised px/s
          velocityBoost = Math.min(1 + speed * 0.4, 1.6);
        }
      }
      lastPos.current = { x: nx, y: ny, t: now };

      rawX.set(nx * velocityBoost);
      rawY.set(ny * velocityBoost);
    },
    [prefersReducedMotion, rawX, rawY]
  );

  const handleLeave = useCallback(() => {
    if (prefersReducedMotion) return;
    rawX.set(0);
    rawY.set(0);
    lastPos.current = null;
  }, [prefersReducedMotion, rawX, rawY]);

  const handleTouchMove = useCallback(
    (e: React.TouchEvent<HTMLDivElement>) => {
      if (prefersReducedMotion) return;
      const touch = e.touches[0];
      const rect = (e.currentTarget as HTMLDivElement).getBoundingClientRect();
      rawX.set((touch.clientX - rect.left) / rect.width - 0.5);
      rawY.set((touch.clientY - rect.top) / rect.height - 0.5);
    },
    [prefersReducedMotion, rawX, rawY]
  );

  if (prefersReducedMotion) {
    return (
      <div className={className} style={{ height: "100%" }}>
        {children}
      </div>
    );
  }

  return (
    <motion.div
      className={className}
      style={{
        height: "100%",
        rotateX,
        rotateY,
        perspective: 600,
        transformOrigin: "center",
      }}
      onMouseMove={handleMove}
      onMouseLeave={handleLeave}
      onTouchMove={handleTouchMove}
      onTouchEnd={handleLeave}
    >
      {children}
    </motion.div>
  );
}
