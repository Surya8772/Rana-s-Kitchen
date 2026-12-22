import type { MenuItem } from "../types/menu";
import React, { Suspense, useEffect, useState } from "react";
import { HeroStatic } from "./HeroStatic";

const Hero3DInner = React.lazy(() => import("./Hero3DInner"));

type Hero3DProps = {
  featured: MenuItem;
};

/**
 * Lazy-loaded 3D hero. Falls back to a CSS static hero when:
 * - prefers-reduced-motion is set
 * - low-end device detected (≤4 cores or ≤4 GB RAM)
 * - the 3D chunk is still loading (Suspense fallback)
 * The 3D chunk is never in the critical path.
 */
export function Hero3D({ featured }: Hero3DProps) {
  const [use3D, setUse3D] = useState(false);
  const prefersReducedMotion =
    typeof window !== "undefined" &&
    window.matchMedia("(prefers-reduced-motion: reduce)").matches;

  const nav = navigator as unknown as { hardwareConcurrency?: number; deviceMemory?: number };
  const isLowEnd =
    typeof navigator !== "undefined" &&
    ((nav.hardwareConcurrency && nav.hardwareConcurrency <= 4) ||
      (nav.deviceMemory && nav.deviceMemory <= 4));

  useEffect(() => {
    if (prefersReducedMotion || isLowEnd) {
      setUse3D(false);
      return;
    }
    setUse3D(true);
  }, [prefersReducedMotion, isLowEnd]);

  if (!use3D) {
    return <HeroStatic featured={featured} />;
  }

  return (
    <section
      className="hero-3d"
      style={{
        position: "relative",
        height: 320,
        borderRadius: 24,
        overflow: "hidden",
        marginBottom: 24,
        backgroundColor: "#F5EBD6",
      }}
    >
      <Suspense fallback={<HeroStatic featured={featured} />}>
        <div
          style={{
            width: "100%",
            height: "100%",
            position: "relative",
          }}
        >
          <Hero3DInner />
        </div>
      </Suspense>
    </section>
  );
}
