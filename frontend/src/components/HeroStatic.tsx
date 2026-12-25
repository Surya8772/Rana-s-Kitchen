/**
 * Static fallback for the 3D hero. Shows a plated dish illustration in CSS,
 * used when WebGL is unavailable, prefers-reduced-motion is set, or the 3D
 * chunk hasn't loaded yet. Never a blank space.
 */
import type { MenuItem } from "../types/menu";
import { formatPrice } from "../api";
import { FoodImage } from "./FoodImage";

type HeroStaticProps = {
  featured: MenuItem;
  onSelect?: (item: MenuItem) => void;
};

export function HeroStatic({ featured, onSelect }: HeroStaticProps) {
  return (
    <section
      className="hero-static"
      aria-label="Featured dish"
      style={{
        position: "relative",
        backgroundColor: "#F5EBD6",
        border: "1px solid #E7D9C0",
        borderRadius: 20,
        overflow: "hidden",
        marginTop: 14,
        marginBottom: 20,
        padding: 20,
        display: "flex",
        flexWrap: "wrap",
        alignItems: "center",
        justifyContent: "space-between",
        gap: 18,
      }}
    >
      <div style={{ flex: "1 1 210px", minWidth: 0 }}>
        <div
          style={{
            fontSize: 11,
            fontWeight: 700,
            letterSpacing: "0.08em",
            textTransform: "uppercase",
            color: "#2F5233",
            marginBottom: 6,
          }}
        >
          Pure Veg · Chef&apos;s Signature
        </div>
        <h2
          style={{
            fontFamily: "Georgia, Cambria, serif",
            fontSize: 26,
            margin: "0 0 8px 0",
            color: "#2A1F17",
            lineHeight: 1.2,
          }}
        >
          {featured.name}
        </h2>
        {featured.description && (
          <p
            style={{
              margin: "0 0 14px 0",
              fontSize: 14,
              color: "#6B5B4A",
              lineHeight: 1.5,
            }}
          >
            {featured.description}
          </p>
        )}
        <div style={{ display: "flex", alignItems: "center", gap: 12 }}>
          <span
            className="tabular-nums"
            style={{ fontSize: 20, fontWeight: 700, color: "#2A1F17" }}
          >
            {formatPrice(featured.price_paise)}
          </span>
          {onSelect && featured.is_available && (
            <button
              type="button"
              className="btn accent"
              style={{ height: 40, padding: "0 16px", fontSize: 14 }}
              onClick={() => onSelect(featured)}
            >
              View &amp; Add
            </button>
          )}
        </div>
      </div>

      <div
        style={{
          flex: "0 0 auto",
          margin: "0 auto",
          borderRadius: "50%",
          padding: 6,
          backgroundColor: "#FFFFFF",
          border: "2px solid #E7D9C0",
          boxShadow: "0 8px 24px rgba(42, 31, 23, 0.12)",
        }}
      >
        <div style={{ borderRadius: "50%", overflow: "hidden", width: 168, height: 168 }}>
          <FoodImage item={featured} width={168} height={168} />
        </div>
      </div>
    </section>
  );
}
