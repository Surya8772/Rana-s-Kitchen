import { useQuery } from "@tanstack/react-query";
import { Link } from "react-router-dom";
import { api, formatPrice } from "../api";
import { Footer } from "../components/Footer";
import { Header } from "../components/Header";
import { useTableStore } from "../store/table";
import type { Order } from "../types/order";

const timeFormat = new Intl.DateTimeFormat("en-IN", {
  timeZone: "Asia/Kolkata",
  day: "numeric",
  month: "short",
  hour: "numeric",
  minute: "2-digit",
});

function statusLabel(status: string): string {
  return status.charAt(0).toUpperCase() + status.slice(1);
}

export function OrdersPage() {
  const tableNumber = useTableStore((state) => state.tableNumber);
  const { data: orders, isLoading, error } = useQuery<Order[], Error>({
    queryKey: ["orders"],
    queryFn: api.getOrders,
  });

  return (
    <div className="app-shell">
      <Header />
      <main className="main">
        <div className="container">
          <h1 className="section-title" style={{ marginBottom: 4 }}>
            Your orders
          </h1>
          <p style={{ color: "#6B5B4A", margin: "0 0 20px" }}>
            {tableNumber ? `Table ${tableNumber}` : ""}
          </p>

          {isLoading && (
            <div className="state">
              <div className="state-title">Loading orders</div>
            </div>
          )}

          {error && (
            <div className="state">
              <div className="state-title">Unable to load orders</div>
              <p style={{ margin: 0, color: "#6B5B4A" }}>{error.message}</p>
            </div>
          )}

          {orders && orders.length === 0 && (
            <div className="state">
              <div className="state-title">No orders yet</div>
              <p style={{ margin: "0 0 16px", color: "#6B5B4A" }}>
                Anything you order will show up here.
              </p>
              <Link to="/menu" className="btn accent" style={{ textDecoration: "none" }}>
                Browse the menu
              </Link>
            </div>
          )}

          {orders?.map((order) => (
            <section
              key={order.id}
              className="card"
              style={{ padding: 16, marginBottom: 14 }}
              aria-label={`Order ${order.id}`}
            >
              <div
                style={{
                  display: "flex",
                  justifyContent: "space-between",
                  alignItems: "baseline",
                  gap: 12,
                }}
              >
                <div>
                  <div style={{ fontWeight: 600, color: "#2A1F17" }}>
                    Order #{order.id}
                  </div>
                  <div style={{ fontSize: 13, color: "#6B5B4A" }}>
                    {timeFormat.format(new Date(order.created_at))} · {statusLabel(order.status)}
                  </div>
                </div>
                <div className="tabular-nums" style={{ fontWeight: 600, color: "#2A1F17" }}>
                  {formatPrice(order.total_paise)}
                </div>
              </div>
              <ul style={{ listStyle: "none", padding: 0, margin: "12px 0 0" }}>
                {order.items.map((line, index) => (
                  <li
                    key={`${order.id}-${index}`}
                    style={{
                      display: "flex",
                      justifyContent: "space-between",
                      gap: 12,
                      fontSize: 14,
                      color: "#2A1F17",
                      padding: "4px 0",
                    }}
                  >
                    <span>
                      {line.quantity} x {line.name}
                    </span>
                    <span className="tabular-nums">{formatPrice(line.line_total_paise)}</span>
                  </li>
                ))}
              </ul>
            </section>
          ))}

          {orders && orders.length > 0 && (
            <Link to="/menu" className="btn" style={{ textDecoration: "none" }}>
              Back to menu
            </Link>
          )}
        </div>
      </main>
      <Footer />
    </div>
  );
}
