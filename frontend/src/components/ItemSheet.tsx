import { useEffect, useState } from "react";
import { motion } from "framer-motion";
import type { MenuItem } from "../types/menu";
import { formatPrice } from "../api";
import { useCartStore } from "../store/cart";
import { FoodImage } from "./FoodImage";
import { NumberRoll } from "./NumberRoll";
import { useHaptic } from "../hooks/useHaptic";

type ItemSheetProps = {
  item: MenuItem;
  onClose: () => void;
  /** Optional callback to open the CartDrawer straight from the sheet. */
  onViewCart?: () => void;
  /** When true, renders the panel in normal document flow inside an external modal wrapper. */
  embedded?: boolean;
};

/**
 * ItemSheet – includes:
 *  - Shared Element Transition: layoutId on image wrapper matches MenuItemCard
 *  - Number Roll: quantity and price animated on change
 *  - Button to Progress: Add button pulses then resets
 *  - Haptic Detents: vibrate on add/quantity change
 */
export function ItemSheet({ item, onClose, onViewCart, embedded = false }: ItemSheetProps) {
  const { lineQuantity, lineNote, addItem, setQuantity, setNote } = useCartStore();
  const qty = lineQuantity(item.id);
  const note = lineNote(item.id);
  const isOpen = qty > 0;
  const [draftNote, setDraftNote] = useState("");
  const [adding, setAdding] = useState(false);
  const haptic = useHaptic();

  useEffect(() => {
    setDraftNote("");
  }, [item.id]);

  const displayNote = isOpen ? note : draftNote;

  function handleNoteChange(value: string) {
    if (isOpen) {
      setNote(item.id, value);
    } else {
      setDraftNote(value.slice(0, 200));
    }
  }

  function handleAdd() {
    addItem(item.id);
    if (draftNote.trim()) {
      setNote(item.id, draftNote);
    }
    haptic(10);
    // Brief button-to-progress burst
    setAdding(true);
    setTimeout(() => setAdding(false), 400);
  }

  function handleQtyChange(delta: 1 | -1) {
    setQuantity(item.id, qty + delta);
    haptic(8);
  }

  const panel = (
    <div
      className="item-sheet-panel"
      style={
        embedded
          ? {
              position: "relative",
              bottom: "auto",
              left: "auto",
              right: "auto",
              borderTop: "none",
              boxShadow: "none",
            }
          : undefined
      }
    >
      <button
        type="button"
        className="item-sheet-close"
        onClick={onClose}
        aria-label="Close item details"
        style={{
          zIndex: 5,
          backgroundColor: "rgba(255, 255, 255, 0.95)",
          boxShadow: "0 2px 8px rgba(42, 31, 23, 0.16)",
        }}
      >
        ×
      </button>
      <div className="item-sheet-content">
        {/* Shared Element: matches layoutId in MenuItemCard */}
        <motion.div layoutId={`item-img-${item.id}`} style={{ overflow: "hidden", borderRadius: 10, marginBottom: 14 }}>
          <FoodImage item={item} width="100%" height={200} />
        </motion.div>

        <h2 className="item-sheet-title" style={{ fontFamily: "Georgia, Cambria, serif", fontSize: 24, margin: "0 0 10px 0" }}>
          {item.name}
        </h2>
        {item.description && (
          <p className="item-sheet-desc" style={{ fontSize: 15, color: "#6B5B4A", margin: "0 0 16px 0" }}>
            {item.description}
          </p>
        )}
        <div className="item-sheet-price" style={{ fontSize: 20, fontWeight: 600, color: "#2A1F17", marginBottom: 16 }}>
          <NumberRoll value={item.price_paise} format={formatPrice} className="tabular-nums" />
        </div>
        <div className="item-sheet-notes">
          <label htmlFor="item-note" style={{ display: "block", fontSize: 14, color: "#2A1F17", marginBottom: 6 }}>
            Note (optional)
          </label>
          <textarea
            id="item-note"
            rows={3}
            className="item-note"
            placeholder="e.g. less spicy"
            maxLength={200}
            value={displayNote}
            disabled={!item.is_available}
            onChange={(e) => handleNoteChange(e.target.value)}
            style={{ width: "100%", padding: 10, border: "1px solid #E7D9C0", borderRadius: 8, fontFamily: "inherit", fontSize: 14, resize: "vertical" }}
          />
        </div>
        <div className="item-sheet-actions" style={{ display: "flex", alignItems: "center", gap: 10 }}>
          {isOpen ? (
            <>
              <button type="button" className="btn" onClick={() => handleQtyChange(-1)} disabled={qty <= 1}>
                −
              </button>
              <NumberRoll
                value={qty}
                className="tabular-nums"
                style={{ minWidth: 24, textAlign: "center", fontWeight: 600 }}
              />
              <button type="button" className="btn accent" onClick={() => { addItem(item.id); haptic(8); }}>
                +
              </button>
              {onViewCart && (
                <button
                  type="button"
                  className="btn accent"
                  onClick={() => {
                    haptic(10);
                    onClose();
                    onViewCart();
                  }}
                  style={{
                    flex: 1,
                    width: "auto",
                    padding: "0 16px",
                    fontSize: 15,
                    whiteSpace: "nowrap",
                  }}
                >
                  Place order · {formatPrice(item.price_paise * qty)}
                </button>
              )}
            </>
          ) : (
            <>
              {!item.is_available && (
                <span className="sold-out" style={{ fontSize: 13 }}>Sold out</span>
              )}
              {/* Button to Progress: scales briefly and shows "✓" on add */}
              <motion.button
                type="button"
                className="btn accent"
                onClick={handleAdd}
                disabled={!item.is_available}
                animate={adding ? { scale: [1, 1.12, 1] } : { scale: 1 }}
                transition={{ duration: 0.35 }}
                style={{ width: "auto", padding: "0 20px", fontSize: 16 }}
              >
                {adding ? "✓" : "Add"}
              </motion.button>
            </>
          )}
        </div>
      </div>
    </div>
  );

  if (embedded) {
    return (
      <section aria-hidden={false} aria-label={item.name}>
        {panel}
      </section>
    );
  }

  return (
    <section className="item-sheet" aria-hidden={false}>
      <div className="item-sheet-backdrop" onClick={onClose} />
      {panel}
    </section>
  );
}
