import type { MenuItem } from "../types/menu";
import { formatPrice } from "../api";
import { CardTilt } from "./CardTilt";
import { FoodImage } from "./FoodImage";

type MenuItemCardProps = {
  item: MenuItem;
  onTap?: (item: MenuItem) => void;
};

export function MenuItemCard({ item, onTap }: MenuItemCardProps) {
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
        style={{ cursor: item.is_available ? "pointer" : "default" }}
      >
        <FoodImage item={item} width={200} height={200} />
        {item.is_jain_friendly && (
          <span className="available-tag jain-tag">
            Jain
            <span
              aria-hidden="true"
              style={{
                width: 10,
                height: 10,
                backgroundColor: "#2F5233",
                borderRadius: 2,
                display: "inline-block",
              }}
            />
          </span>
        )}
        {!item.is_available && (
          <span className="available-tag sold-out">Sold out</span>
        )}
        <h3 className="item-name" style={{ fontFamily: "Georgia, Cambria, serif", fontSize: 18, margin: "10px 0 6px 0", color: "#2A1F17" }}>
          {item.name}
        </h3>
        {item.description && (
          <p style={{ fontSize: 14, color: "#6B5B4A", margin: "0 0 10px 0" }}>{item.description}</p>
        )}
        <div style={{ display: "flex", justifyContent: "space-between", alignItems: "baseline", gap: 8 }}>
          <span className="tabular-nums" style={{ fontSize: 18, fontWeight: 600, color: "#2A1F17" }}>
            {formatPrice(item.price_paise)}
          </span>
        </div>
      </article>
    </CardTilt>
  );
}
