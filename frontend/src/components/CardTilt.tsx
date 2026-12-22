import React, { useRef, useCallback } from "react";

type CardTiltProps = {
  children: React.ReactElement;
  className?: string;
  maxTilt?: number;
};

/**
 * Card that tilts slightly on hover/touch using CSS 3D transforms.
 * No heavy per-card WebGL. Respects prefers-reduced-motion.
 */
export function CardTilt({
  children,
  className = "",
  maxTilt = 6,
}: CardTiltProps) {
  const ref = useRef<HTMLDivElement>(null);
  const prefersReducedMotion =
    typeof window !== "undefined" &&
    window.matchMedia("(prefers-reduced-motion: reduce)").matches;

  const handleMove = useCallback(
    (e: React.MouseEvent<HTMLDivElement>) => {
      if (prefersReducedMotion || !ref.current) return;
      const rect = ref.current.getBoundingClientRect();
      const x = e.clientX - rect.left;
      const y = e.clientY - rect.top;
      const centerX = rect.width / 2;
      const centerY = rect.height / 2;
      const rotateX = ((y - centerY) / centerY) * -maxTilt;
      const rotateY = ((x - centerX) / centerX) * maxTilt;
      ref.current.style.transform = `perspective(600px) rotateX(${rotateX}deg) rotateY(${rotateY}deg)`;
      ref.current.style.transition = "transform 0.1s ease-out";
    },
    [prefersReducedMotion, maxTilt]
  );

  const handleLeave = useCallback(() => {
    if (prefersReducedMotion || !ref.current) return;
    ref.current.style.transform = "perspective(600px) rotateX(0) rotateY(0)";
    ref.current.style.transition = "transform 0.4s ease-out";
  }, [prefersReducedMotion]);

  const handleTouchStart = useCallback(
    (e: React.TouchEvent<HTMLDivElement>) => {
      if (prefersReducedMotion || !ref.current) return;
      const touch = e.touches[0];
      const rect = ref.current.getBoundingClientRect();
      const x = touch.clientX - rect.left;
      const y = touch.clientY - rect.top;
      const centerX = rect.width / 2;
      const centerY = rect.height / 2;
      const rotateX = ((y - centerY) / centerY) * -maxTilt;
      const rotateY = ((x - centerX) / centerX) * maxTilt;
      ref.current.style.transform = `perspective(600px) rotateX(${rotateX}deg) rotateY(${rotateY}deg)`;
    },
    [prefersReducedMotion, maxTilt]
  );

  const handleTouchEnd = useCallback(() => {
    if (prefersReducedMotion || !ref.current) return;
    ref.current.style.transform = "perspective(600px) rotateX(0) rotateY(0)";
  }, [prefersReducedMotion]);

  return (
    <div
      ref={ref}
      className={className}
      style={{
        transform: prefersReducedMotion ? "none" : "perspective(600px)",
        transition: prefersReducedMotion ? "none" : "transform 0.4s ease-out",
        transformOrigin: "center",
      }}
      onMouseMove={handleMove}
      onMouseLeave={handleLeave}
      onTouchStart={handleTouchStart}
      onTouchEnd={handleTouchEnd}
    >
      {children}
    </div>
  );
}
