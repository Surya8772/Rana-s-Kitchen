import { useTableStore } from "../store/table";

/**
 * Persistent "Table N" badge shown throughout the customer UI.
 */
export function TableBadge() {
  const { tableNumber, tableLabel } = useTableStore();

  if (!tableNumber) return null;

  return (
    <span
      className="table-badge"
      style={{
        display: "inline-flex",
        alignItems: "center",
        whiteSpace: "nowrap",
        backgroundColor: "#2A1F17",
        color: "#FAF3E8",
        padding: "3px 10px",
        borderRadius: 999,
        fontSize: 12,
        fontWeight: 600,
      }}
    >
      {tableLabel ? `${tableLabel}` : `Table ${tableNumber}`}
    </span>
  );
}
