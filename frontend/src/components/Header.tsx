import { useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { Link } from "react-router-dom";
import { api } from "../api";
import { Logo } from "./Logo";
import { useTableStore } from "../store/table";

export function Header() {
  const { data: restaurant } = useQuery({
    queryKey: ["restaurant"],
    queryFn: api.getRestaurant,
  });
  const tableNumber = useTableStore((state) => state.tableNumber);
  const [waiterMsg, setWaiterMsg] = useState<string | null>(null);
  const [calling, setCalling] = useState(false);

  const name = restaurant?.name || "RANA's Kitchen";

  async function handleCallWaiter() {
    if (calling) return;
    setCalling(true);
    setWaiterMsg(null);
    try {
      await api.callWaiter();
      setWaiterMsg("Waiter notified");
    } catch (err) {
      setWaiterMsg(err instanceof Error ? err.message : "Please wait before calling again.");
    } finally {
      setCalling(false);
    }
  }

  return (
    <header className="header">
      <div className="header-inner">
        <div
          className="brand"
          style={{
            display: "inline-flex",
            alignItems: "center",
            gap: 6,
            fontSize: 17,
            whiteSpace: "nowrap",
          }}
        >
          <Logo size={24} />
          {name}
          <span className="veg-mark" aria-label="Pure veg" />
        </div>
        {tableNumber && (
          <div style={{ marginLeft: "auto", display: "flex", alignItems: "center", gap: 8 }}>
            {waiterMsg && (
              <span role="status" style={{ fontSize: 12, color: "#2F5233", fontWeight: 600 }}>
                {waiterMsg}
              </span>
            )}
            <button
              type="button"
              className="btn"
              onClick={handleCallWaiter}
              disabled={calling}
              style={{ padding: "0 12px", fontSize: 13 }}
            >
              {calling ? "Calling…" : "Call waiter"}
            </button>
            <Link
              to="/orders"
              className="btn"
              style={{ textDecoration: "none", padding: "0 12px", fontSize: 13 }}
            >
              Orders
            </Link>
          </div>
        )}
      </div>
    </header>
  );
}
