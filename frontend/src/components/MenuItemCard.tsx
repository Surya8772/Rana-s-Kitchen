import { motion } from "framer-motion";
import type { MenuItem } from "../types/menu";
import { formatPrice } from "../api";
import { useCartStore } from "../store/cart";
import { useHaptic } from "../hooks/useHaptic";
import { CardTilt } from "./CardTilt";
import { FoodImage } from "./FoodImage";
import { LiquidHeart } from "./LiquidHeart";

type MenuItemCardProps = {
  item: MenuItem;
  onTap?: (item: MenuItem) => void;
};

const SPICE_LABELS = ["No spice", "Mild", "Medium", "Spicy"] as const;

function SpiceIndicator({ level }: { level: number }) {
  const clamped = Math.max(0, Math.min(3, level));
  return (
    <span
      title={`Spice level: ${SPICE_LABELS[clamped]}`}
      style={{
        display: "inline-flex",
        alignItems: "center",
        gap: 4,
        fontSize: 12,
        color: "#6B5B4A",
      }}
    >
      <span aria-hidden="true" style={{ display: "inline-flex", gap: 2 }}>
        {[1, 2, 3].map((dot) => (
          <span
            key={dot}
            style={{
              width: 6,
              height: 6,
              borderRadius: "50%",
              backgroundColor: dot <= clamped ? "#B5542F" : "#E7D9C0",
            }}
          />
        ))}
      </span>
      {SPICE_LABELS[clamped]}
    </span>
  );
}

/**
 * MenuItemCard – full-bleed image, balanced metadata row, and quick-add footer.
 * Includes:
 *  - Shared Element Transition: layoutId on the image wrapper matches ItemSheet
 *  - Liquid Heart: decorative favourite toggle on the top-right of the image
 *  - Velocity Tilt: via CardTilt
 */
export function MenuItemCard({ item, onTap }: MenuItemCardProps) {
  const qty = useCartStore((state) => state.lineQuantity(item.id));
  const addItem = useCartStore((state) => state.addItem);
  const haptic = useHaptic();

  function handleQuickAdd(e: React.MouseEvent<HTMLButtonElement>) {
    e.stopPropagation();
    if (!item.is_available) return;
    addItem(item.id);
    haptic(10);
  }

  return (
    <CardTilt maxTilt={4}>
      <article
        className="card"
        role="button"
        tabIndex={0}
        aria-label={item.is_available ? item.name : `${item.name}, sold out`}
        onClick={() => onTap && item.is_available && onTap(item)}
        onKeyDown={(e) => {
          if (e.key === "Enter" || e.key === " ") {
            e.preventDefault();
            if (onTap && item.is_available) onTap(item);
          }
        }}
        style={{
          cursor: item.is_available ? "pointer" : "default",
          position: "relative",
          padding: 0,
          overflow: "hidden",
          display: "flex",
          flexDirection: "column",
          height: "100%",
        }}
      >
        {/* Full-width image with overlay badges */}
        <div style={{ position: "relative", width: "100%" }}>
          <motion.div layoutId={`item-img-${item.id}`} style={{ overflow: "hidden", width: "100%" }}>
            <FoodImage item={item} width="100%" height={180} borderRadius={0} />
          </motion.div>

          {/* Dietary / availability badges – top-left overlay */}
          <div
            style={{
              position: "absolute",
              top: 10,
              left: 10,
              display: "flex",
              gap: 6,
              flexWrap: "wrap",
              zIndex: 2,
            }}
          >
            {item.is_jain_friendly && (
              <span
                className="available-tag jain-tag"
                style={{
                  marginBottom: 0,
                  backgroundColor: "rgba(255, 255, 255, 0.94)",
                  fontSize: 11,
                }}
              >
                Jain
                <span
                  aria-hidden="true"
                  style={{
                    width: 8,
                    height: 8,
                    backgroundColor: "#2F5233",
                    borderRadius: 2,
                    display: "inline-block",
                  }}
                />
              </span>
            )}
            {!item.is_available && (
              <span
                className="available-tag sold-out"
                style={{
                  marginBottom: 0,
                  backgroundColor: "rgba(255, 255, 255, 0.94)",
                  fontSize: 11,
                }}
              >
                Sold out
              </span>
            )}
          </div>

          {/* Liquid Heart – top-right overlay */}
          <div
            style={{
              position: "absolute",
              top: 8,
              right: 8,
              zIndex: 2,
              backgroundColor: "rgba(255, 255, 255, 0.88)",
              borderRadius: "50%",
              display: "inline-flex",
            }}
          >
            <LiquidHeart size={22} />
          </div>
        </div>

        {/* Balanced card content */}
        <div
          style={{
            padding: "12px 14px 14px",
            display: "flex",
            flexDirection: "column",
            flex: 1,
            gap: 8,
          }}
        >
          <h3
            className="item-name"
            style={{
              fontFamily: "Georgia, Cambria, serif",
              fontSize: 17,
              lineHeight: 1.25,
              margin: 0,
              color: "#2A1F17",
            }}
          >
            {item.name}
          </h3>

          {item.description && (
            <p
              style={{
                fontSize: 13,
                lineHeight: 1.45,
                color: "#6B5B4A",
                margin: 0,
                display: "-webkit-box",
                WebkitLineClamp: 2,
                WebkitBoxOrient: "vertical",
                overflow: "hidden",
              }}
            >
              {item.description}
            </p>
          )}

          {/* Metadata row: Pure veg + Spice level */}
          <div
            style={{
              display: "flex",
              alignItems: "center",
              justifyContent: "space-between",
              gap: 8,
              flexWrap: "wrap",
              paddingTop: 2,
            }}
          >
            <span
              style={{
                display: "inline-flex",
                alignItems: "center",
                gap: 5,
                fontSize: 12,
                color: "#2F5233",
                fontWeight: 500,
              }}
            >
              <span
                aria-hidden="true"
                style={{
                  width: 11,
                  height: 11,
                  border: "1.5px solid #2F5233",
                  borderRadius: 2,
                  display: "inline-flex",
                  alignItems: "center",
                  justifyContent: "center",
                }}
              >
                <span
                  style={{
                    width: 5,
                    height: 5,
                    borderRadius: "50%",
                    backgroundColor: "#2F5233",
                  }}
                />
              </span>
              Pure Veg
            </span>
            <SpiceIndicator level={item.spice_level} />
          </div>

          {/* Footer row anchored to bottom so all cards align */}
          <div
            style={{
              marginTop: "auto",
              paddingTop: 10,
              borderTop: "1px solid var(--surface-muted)",
              display: "flex",
              justifyContent: "space-between",
              alignItems: "center",
              gap: 8,
            }}
          >
            <span
              className="tabular-nums"
              style={{ fontSize: 17, fontWeight: 700, color: "#2A1F17" }}
            >
              {formatPrice(item.price_paise)}
            </span>
            <button
              type="button"
              className={`btn ${item.is_available ? "accent" : ""}`}
              disabled={!item.is_available}
              onClick={handleQuickAdd}
              aria-label={`Add ${item.name} to cart`}
              style={{
                height: 32,
                padding: "0 12px",
                fontSize: 13,
                borderRadius: 8,
                whiteSpace: "nowrap",
              }}
            >
              {!item.is_available ? "Unavailable" : qty > 0 ? `In cart (${qty}) +` : "Add +"}
            </button>
          </div>
        </div>
      </article>
    </CardTilt>
  );
}
