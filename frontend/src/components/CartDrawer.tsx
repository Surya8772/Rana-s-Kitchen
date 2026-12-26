import { useRef, useState } from "react";
import { useNavigate } from "react-router-dom";
import type { MenuItem } from "../types/menu";
import type { Order } from "../types/order";
import { api, formatPrice, queryClient } from "../api";
import { newIdempotencyKey } from "../lib/idempotency";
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

  const navigate = useNavigate();
  const [submitting, setSubmitting] = useState(false);
  const [orderNote, setOrderNote] = useState("");
  const [error, setError] = useState<string | null>(null);
  const pendingKey = useRef<string | null>(null);

  async function placeOrder() {
    if (submitting || lines.length === 0) return;
    setSubmitting(true);
    setError(null);
    // Reuse the key on retry so a lost response cannot create a second order.
    const key = pendingKey.current ?? newIdempotencyKey();
    pendingKey.current = key;
    try {
      const created = await api.placeOrder(lines, key, orderNote.trim());
      pendingKey.current = null;
      queryClient.setQueryData<Order[]>(["orders"], (old) =>
        old ? [created, ...old.filter((o) => o.id !== created.id)] : [created]
      );
      setOrderNote("");
      clear();
      onClose();
      navigate("/orders");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Unable to place the order.");
    } finally {
      setSubmitting(false);
    }
  }

  if (!open) return null;

  return (
    <aside className="cart-drawer" aria-hidden={false} aria-modal="true" role="dialog" aria-label="Your cart">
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
                      {line.note && (
                        <div style={{ fontSize: 12, color: "#6B5B4A", fontStyle: "italic" }}>
                          Note: {line.note}
                        </div>
                      )}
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
            <div style={{ marginBottom: 14 }}>
              <label htmlFor="order-note" style={{ display: "block", fontSize: 13, color: "#6B5B4A", marginBottom: 4 }}>
                Order note (optional)
              </label>
              <input
                id="order-note"
                type="text"
                maxLength={500}
                value={orderNote}
                onChange={(e) => setOrderNote(e.target.value)}
                placeholder="e.g. serve starters first"
                style={{ width: "100%", height: 40, padding: "0 10px", border: "1px solid #E7D9C0", borderRadius: 8, fontFamily: "inherit", fontSize: 14 }}
              />
            </div>
            <div className="cart-total" style={{ display: "flex", justifyContent: "space-between", fontSize: 18, fontWeight: 600, marginBottom: 16, color: "#2A1F17" }}>
              <span>Total</span>
              <span className="tabular-nums">{formatPrice(subtotal)}</span>
            </div>
            <button
              type="button"
              className="btn accent"
              style={{ width: "100%", height: 48 }}
              onClick={placeOrder}
              disabled={submitting}
            >
              {submitting ? "Placing order" : "Place order"}
            </button>
            {error && (
              <p role="alert" style={{ color: "#B5542F", fontSize: 14, marginTop: 10 }}>
                {error}
              </p>
            )}
            <button type="button" className="btn" style={{ width: "100%", marginTop: 8 }} onClick={clear}>
              Clear cart
            </button>
          </>
        )}
      </div>
    </aside>
  );
}
