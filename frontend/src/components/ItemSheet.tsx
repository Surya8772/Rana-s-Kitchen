import { useEffect, useState } from "react";
import type { MenuItem } from "../types/menu";
import { formatPrice } from "../api";
import { useCartStore } from "../store/cart";

type ItemSheetProps = {
  item: MenuItem;
  onClose: () => void;
};

export function ItemSheet({ item, onClose }: ItemSheetProps) {
  const { lineQuantity, lineNote, addItem, setQuantity, setNote } = useCartStore();
  const qty = lineQuantity(item.id);
  const note = lineNote(item.id);
  const isOpen = qty > 0;
  const [draftNote, setDraftNote] = useState("");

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
  }

  // The sheet is mounted only while an item is selected (see Menu); cart state
  // switches the buttons, not the sheet's visibility.
  return (
    <section className="item-sheet" aria-hidden={false}>
      <div className="item-sheet-backdrop" onClick={onClose} />
      <div className="item-sheet-panel">
        <button
          type="button"
          className="item-sheet-close"
          onClick={onClose}
          aria-label="Close item details"
        >
          ×
        </button>
        <div className="item-sheet-content">
          <h2 className="item-sheet-title" style={{ fontFamily: "Georgia, Cambria, serif", fontSize: 24, margin: "0 0 10px 0" }}>
            {item.name}
          </h2>
          {item.description && (
            <p className="item-sheet-desc" style={{ fontSize: 15, color: "#6B5B4A", margin: "0 0 16px 0" }}>
              {item.description}
            </p>
          )}
          <div className="item-sheet-price" style={{ fontSize: 20, fontWeight: 600, color: "#2A1F17", marginBottom: 16 }}>
            {formatPrice(item.price_paise)}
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
          <div className="item-sheet-actions" style={{ display: "flex", gap: 10 }}>
            {isOpen ? (
              <>
                <button type="button" className="btn" onClick={() => setQuantity(item.id, qty - 1)} disabled={qty <= 1}>
                  −
                </button>
                <span className="tabular-nums" style={{ fontSize: 18, fontWeight: 600 }}>{qty}</span>
                <button type="button" className="btn accent" onClick={() => addItem(item.id)}>
                  +
                </button>
              </>
            ) : (
              <>
                {!item.is_available && (
                  <span className="sold-out" style={{ fontSize: 13 }}>Sold out</span>
                )}
                <button
                  type="button"
                  className="btn accent"
                  onClick={handleAdd}
                  disabled={!item.is_available}
                  style={{ width: "auto", padding: "0 20px", fontSize: 16 }}
                >
                  Add
                </button>
              </>
            )}
          </div>
        </div>
      </div>
    </section>
  );
}
