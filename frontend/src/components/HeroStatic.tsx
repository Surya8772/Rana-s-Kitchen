/**
 * Static fallback for the 3D hero. Shows a plated dish illustration in CSS,
 * used when WebGL is unavailable, prefers-reduced-motion is set, or the 3D
 * chunk hasn't loaded yet. Never a blank space.
 */
import type { MenuItem } from "../types/menu";

type HeroStaticProps = {
  featured: MenuItem;
};

export function HeroStatic({ featured }: HeroStaticProps) {
  return (
    <section
      className="hero-static"
      aria-label="Featured dish"
      style={{
        position: "relative",
        height: 320,
        backgroundColor: "#F5EBD6",
        borderRadius: 24,
        overflow: "hidden",
        marginBottom: 24,
        display: "flex",
        alignItems: "center",
        justifyContent: "center",
      }}
    >
      <div
        style={{
          width: 220,
          height: 220,
          backgroundColor: "#FFFFFF",
          border: "2px solid #E7D9C0",
          borderRadius: "50%",
          boxShadow: "0 8px 24px rgba(42, 31, 23, 0.12)",
          display: "flex",
          alignItems: "center",
          justifyContent: "center",
          position: "relative",
        }}
      >
        <span
          style={{
            fontFamily: "Georgia, Cambria, serif",
            fontSize: 56,
            color: "#D9822B",
            fontWeight: 400,
          }}
        >
          {featured.name.slice(0, 1)}
        </span>
      </div>
      <div
        style={{
          position: "absolute",
          bottom: 20,
          left: 280,
          maxWidth: 300,
        }}
      >
        <h2
          style={{
            fontFamily: "Georgia, Cambria, serif",
            fontSize: 32,
            margin: "0 0 8px 0",
            color: "#2A1F17",
            lineHeight: 1.2,
          }}
        >
          {featured.name}
        </h2>
        <p
          style={{
            margin: 0,
            fontSize: 15,
            color: "#6B5B4A",
            lineHeight: 1.5,
          }}
        >
          {featured.description}
        </p>
      </div>
    </section>
  );
}
