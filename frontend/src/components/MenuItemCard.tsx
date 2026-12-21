import { formatPrice } from "../api";

type MenuItemCardProps = {
  item: {
    id: number;
    name: string;
    description: string;
    price_paise: number;
    is_available: boolean;
    spice_level: number;
    is_jain_friendly: boolean;
    image_is_placeholder: boolean;
  };
};

export function MenuItemCard({ item }: MenuItemCardProps) {
  return (
    <article className="card">
      {item.is_jain_friendly && (
        <span className="available-tag jain-tag">
          Jain
          <span
            aria-hidden="true"
            style={{ width: 10, height: 10, backgroundColor: "#2F5233", borderRadius: 2, display: "inline-block" }}
          />
        </span>
      )}
      <h3 className="item-name" style={{ fontFamily: "Georgia, Cambria, serif", fontSize: 18, margin: "0 0 6px 0", color: "#2A1F17" }}>
        {item.name}
      </h3>
      {item.description && (
        <p style={{ fontSize: 14, color: "#6B5B4A", margin: "0 0 10px 0" }}>{item.description}</p>
      )}
      <div style={{ display: "flex", justifyContent: "space-between", alignItems: "baseline", gap: 8 }}>
        <span className="tabular-nums" style={{ fontSize: 18, fontWeight: 600, color: "#2A1F17" }}>
          {formatPrice(item.price_paise)}
        </span>
        {!item.is_available && <span className="sold-out" style={{ fontSize: 12 }}>Sold out</span>}
      </div>
    </article>
  );
}
