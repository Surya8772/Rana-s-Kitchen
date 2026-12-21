import type { MenuItem } from "../types/menu";
import { formatPrice } from "../api";
import { useCartStore } from "../store/cart";

type CartDrawerProps = {
  open: boolean;
  itemsById: Record<number, MenuItem>;
  onClose: () => void;
};

export function CartDrawer({
  open,
  itemsById,
  onClose,
}: CartDrawerProps) {
  const {
    lines,
    addItem,
    setQuantity,
    removeItem,
    clear,
  } = useCartStore();
  const subtotal = lines.reduce(
    (sum, line) => sum + (itemsById[line.menuItemId]?.price_paise || 0) * line.quantity,
    0
  );

  if (!open) return null;

  return (
    <aside className="cart-drawer" aria-modal="true" role="dialog" aria-label="Your cart">
      <div className="cart-drawer-backdrop" onClick={onClose} />
      <div className="cart-drawer-panel">
        <button
          type="button"
          className="cart-drawer-close"
          onClick={onClose}
          aria-label="Close cart"
        >
          ×
        </button>
        <h2 className="cart-title" style={{ fontFamily: "Georgia, Cambria, serif", fontSize: 22, margin: "0 0 14px 0" }}>
          Your cart
        </h2>
        {lines.length === 0 ? (
          <div className="cart-empty" style={{ color: "#6B5B4A", textAlign: "center", padding: 24 }}>
            Your cart is empty.
          </div>
        ) : (
          <>
            <div className="cart-list" style={{ display: "flex", flexDirection: "column", gap: 12, marginBottom: 20 }}>
              {lines.map((line) => {
                const item = itemsById[line.menuItemId];
                if (!item) return null;
                return (
                  <div
                    key={item.id}
                    className="cart-line"
                    style={{ display: "flex", justifyContent: "space-between", alignItems: "center", gap: 10, paddingBottom: 8, borderBottom: "1px solid #E7D9C0" }}
                  >
                    <div style={{ flex: 1, minWidth: 0 }}>
                      <div style={{ fontWeight: 600, color: "#2A1F17", fontSize: 15 }}>{item.name}</div>
                      <div style={{ fontSize: 13, color: "#6B5B4A" }}>
                        {formatPrice(item.price_paise)} each
                      </div>
                    </div>
                    <div style={{ display: "flex", alignItems: "center", gap: 8 }}>
                      <button
                        type="button"
                        className="btn"
                        onClick={() => setQuantity(item.id, line.quantity - 1)}
                        aria-label={`Reduce ${item.name} quantity`}
                        style={{ height: 36, padding: "0 8px" }}
                      >
                        −
                      </button>
                      <span className="tabular-nums" style={{ fontSize: 16, fontWeight: 600, minWidth: 20, textAlign: "center" }}>
                        {line.quantity}
                      </span>
                      <button
                        type="button"
                        className="btn accent"
                        onClick={() => addItem(item.id)}
                        aria-label={`Increase ${item.name} quantity`}
                        style={{ height: 36, padding: "0 8px" }}
                      >
                        +
                      </button>
                      <button
                        type="button"
                        className="btn"
                        onClick={() => removeItem(item.id)}
                        aria-label={`Remove ${item.name}`}
                        style={{ height: 36, padding: "0 8px", color: "#B5542F", borderColor: "#B5542F" }}
                      >
                        Remove
                      </button>
                    </div>
                    <div style={{ fontWeight: 600, color: "#2A1F17" }}>
                      {formatPrice(item.price_paise * line.quantity)}
                    </div>
                  </div>
                );
              })}
            </div>
            <div className="cart-total" style={{ display: "flex", justifyContent: "space-between", fontSize: 18, fontWeight: 600, marginBottom: 16, color: "#2A1F17" }}>
              <span>Total</span>
              <span className="tabular-nums">{formatPrice(subtotal)}</span>
            </div>
            <button type="button" className="btn accent" style={{ width: "100%", height: 48 }}>
              Continue to order
            </button>
            <button type="button" className="btn" style={{ width: "100%", marginTop: 8 }} onClick={clear}>
              Clear cart
            </button>
          </>
        )}
      </div>
    </aside>
  );
}
