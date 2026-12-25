import { useTableStore } from "../store/table";

/**
 * Persistent "Table N" badge shown throughout the customer UI.
 */
export function TableBadge() {
  const { tableNumber, tableLabel } = useTableStore();

  if (!tableNumber) return null;

  return (
    <div
      className="table-badge"
      style={{
        position: "fixed",
        bottom: 20,
        left: 16,
        zIndex: 55,
        backgroundColor: "#2A1F17",
        color: "#FAF3E8",
        padding: "8px 14px",
        borderRadius: 20,
        fontSize: 13,
        fontWeight: 600,
        border: "1px solid #E7D9C0",
        boxShadow: "0 2px 8px rgba(42, 31, 23, 0.16)",
      }}
    >
      {tableLabel ? `${tableLabel}` : `Table ${tableNumber}`}
    </div>
  );
}
