import { useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { api, API_BASE, formatPrice } from "../api";
import { ScrollButtons } from "../components/ScrollButtons";
import type { Order } from "../types/order";
import type { Bill } from "../types/billing";
import type { HistoryKind } from "../types/staff";

export function AdminHistoryPage() {
  const [kind, setKind] = useState<HistoryKind>("orders");
  const [dateFrom, setDateFrom] = useState("");
  const [dateTo, setDateTo] = useState("");
  const [table, setTable] = useState("");
  const [statusFilter, setStatusFilter] = useState("");
  const [method, setMethod] = useState("");
  const [q, setQ] = useState("");
  const [page, setPage] = useState(1);

  const [selectedOrder, setSelectedOrder] = useState<Order | null>(null);
  const [selectedBill, setSelectedBill] = useState<Bill | null>(null);

  const params = new URLSearchParams();
  params.set("page", String(page));
  if (dateFrom) params.set("date_from", dateFrom);
  if (dateTo) params.set("date_to", dateTo);
  if (table) params.set("table", table);
  if (statusFilter) params.set("status", statusFilter);
  if (method) params.set("method", method);
  if (q) params.set("q", q);

  const { data, isLoading, error } = useQuery({
    queryKey: ["admin-history", kind, params.toString()],
    queryFn: () => api.getAdminHistory(kind, params.toString()),
  });

  const csvHref = `${API_BASE}/v1/admin/history/${kind}/?${params.toString()}&export=csv`;

  return (
    <div style={{ display: "flex", flexDirection: "column", gap: 16 }}>
      <div className="card" style={{ padding: 16 }}>
        <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", gap: 12, flexWrap: "wrap", marginBottom: 14 }}>
          <div style={{ display: "flex", gap: 8, flexWrap: "wrap" }}>
            {(["orders", "bills", "payments", "sessions"] as HistoryKind[]).map((k) => (
              <button
                key={k}
                type="button"
                className={`filter-chip ${kind === k ? "active" : ""}`}
                onClick={() => {
                  setKind(k);
                  setPage(1);
                  setSelectedOrder(null);
                  setSelectedBill(null);
                }}
              >
                {k.charAt(0).toUpperCase() + k.slice(1)}
              </button>
            ))}
          </div>
          <a href={csvHref} className="btn" style={{ height: 36, fontSize: 13, textDecoration: "none" }}>
            Export CSV
          </a>
        </div>

        <div style={{ display: "flex", gap: 10, flexWrap: "wrap", alignItems: "flex-end" }}>
          <FilterInput label="From" type="date" value={dateFrom} onChange={(v) => { setDateFrom(v); setPage(1); }} />
          <FilterInput label="To" type="date" value={dateTo} onChange={(v) => { setDateTo(v); setPage(1); }} />
          <FilterInput label="Table #" type="number" value={table} onChange={(v) => { setTable(v); setPage(1); }} />
          <FilterInput label="Status" value={statusFilter} onChange={(v) => { setStatusFilter(v); setPage(1); }} placeholder="e.g. paid" />
          {(kind === "bills" || kind === "payments") && (
            <FilterInput label="Method" value={method} onChange={(v) => { setMethod(v); setPage(1); }} placeholder="cash / razorpay" />
          )}
          <FilterInput label="Search" value={q} onChange={(v) => { setQ(v); setPage(1); }} placeholder="Invoice # or Order ID" />
        </div>
      </div>

      {isLoading && <p>Loading {kind}…</p>}
      {error && <p role="alert" style={{ color: "#B5542F" }}>{error.message}</p>}

      {data && (
        <div className="card" style={{ padding: 16 }}>
          <ScrollButtons direction="horizontal" step={240}>
            <table style={{ width: "100%", borderCollapse: "collapse", fontSize: 13 }}>
            <thead>
              <tr style={{ textAlign: "left", borderBottom: "1px solid #E7D9C0" }}>
                <th style={{ padding: 8 }}>ID / Invoice</th>
                <th style={{ padding: 8 }}>Table</th>
                <th style={{ padding: 8 }}>Status</th>
                <th style={{ padding: 8 }}>Amount</th>
                <th style={{ padding: 8 }}>Created</th>
                {(kind === "orders" || kind === "bills") && <th style={{ padding: 8 }}>Detail</th>}
              </tr>
            </thead>
            <tbody>
              {data.results.map((row: Record<string, unknown>) => (
                <tr key={String(row.id)} style={{ borderBottom: "1px solid #F5EBD6" }}>
                  <td style={{ padding: 8 }}>
                    {String(row.invoice_number || `#${row.id}`)}
                  </td>
                  <td style={{ padding: 8 }}>Table {String(row.table_number)}</td>
                  <td style={{ padding: 8 }}>
                    {String(row.status)}
                    {row.method ? ` (${String(row.method)})` : ""}
                  </td>
                  <td className="tabular-nums" style={{ padding: 8 }}>
                    {typeof row.total_paise === "number"
                      ? formatPrice(row.total_paise)
                      : typeof row.amount_paise === "number"
                      ? formatPrice(row.amount_paise)
                      : "—"}
                  </td>
                  <td style={{ padding: 8 }}>
                    {new Date(String(row.created_at)).toLocaleString("en-IN", { timeZone: "Asia/Kolkata" })}
                  </td>
                  {(kind === "orders" || kind === "bills") && (
                    <td style={{ padding: 8 }}>
                      <button
                        type="button"
                        className="btn"
                        style={{ height: 30, padding: "0 10px", fontSize: 12 }}
                        onClick={async () => {
                          if (kind === "orders") {
                            setSelectedBill(null);
                            setSelectedOrder(await api.getAdminOrderDetail(Number(row.id)));
                          } else {
                            setSelectedOrder(null);
                            setSelectedBill(await api.getAdminBillDetail(Number(row.id)));
                          }
                        }}
                      >
                        Inspect
                      </button>
                    </td>
                  )}
                </tr>
              ))}
            </tbody>
            </table>
          </ScrollButtons>

          <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginTop: 12 }}>
            <span style={{ fontSize: 12, color: "#6B5B4A" }}>Total: {data.count}</span>
            <div style={{ display: "flex", gap: 8 }}>
              <button type="button" className="btn" style={{ height: 32, fontSize: 12 }} disabled={!data.previous} onClick={() => setPage((p) => Math.max(1, p - 1))}>
                Previous
              </button>
              <button type="button" className="btn" style={{ height: 32, fontSize: 12 }} disabled={!data.next} onClick={() => setPage((p) => p + 1)}>
                Next
              </button>
            </div>
          </div>
        </div>
      )}

      {selectedOrder && (
        <section className="card" style={{ padding: 16 }} aria-label="Order detail">
          <h3 style={{ fontFamily: "Georgia, Cambria, serif", margin: "0 0 8px" }}>
            Order #{selectedOrder.id} (Table {selectedOrder.table_number})
          </h3>
          <ul style={{ margin: "0 0 10px", paddingLeft: 18, fontSize: 14 }}>
            {selectedOrder.items.map((it, idx) => (
              <li key={idx}>
                {it.quantity} x {it.name} — {formatPrice(it.line_total_paise)}
                {it.note ? ` (${it.note})` : ""}
              </li>
            ))}
          </ul>
          {selectedOrder.events && selectedOrder.events.length > 0 && (
            <>
              <h4 style={{ fontSize: 14, margin: "8px 0 4px" }}>Event Log</h4>
              <ul style={{ margin: 0, paddingLeft: 18, fontSize: 13, color: "#6B5B4A" }}>
                {selectedOrder.events.map((ev) => (
                  <li key={ev.id}>
                    {new Date(ev.created_at).toLocaleString("en-IN", { timeZone: "Asia/Kolkata" })} —{" "}
                    {ev.actor_name}: {ev.from_status ? `${ev.from_status} -> ` : ""}
                    {ev.to_status}
                    {ev.note ? ` (${ev.note})` : ""}
                  </li>
                ))}
              </ul>
            </>
          )}
        </section>
      )}

      {selectedBill && (
        <section className="card" style={{ padding: 16 }} aria-label="Bill detail">
          <h3 style={{ fontFamily: "Georgia, Cambria, serif", margin: "0 0 8px" }}>
            {selectedBill.invoice_number} (Table {selectedBill.table_number}) — {selectedBill.status}
          </h3>
          <ul style={{ margin: "0 0 10px", paddingLeft: 18, fontSize: 14 }}>
            {selectedBill.lines.map((l, idx) => (
              <li key={idx}>
                {l.quantity} x {l.name} — {formatPrice(l.line_total_paise)}
              </li>
            ))}
          </ul>
          <p style={{ margin: 0, fontWeight: 600 }}>Total: {formatPrice(selectedBill.total_paise)}</p>
        </section>
      )}
    </div>
  );
}

function FilterInput({
  label,
  value,
  onChange,
  type = "text",
  placeholder,
}: {
  label: string;
  value: string;
  onChange: (v: string) => void;
  type?: string;
  placeholder?: string;
}) {
  return (
    <div>
      <label style={{ display: "block", fontSize: 12, color: "#6B5B4A", marginBottom: 3 }}>{label}</label>
      <input
        type={type}
        value={value}
        placeholder={placeholder}
        onChange={(e) => onChange(e.target.value)}
        style={{ height: 36, padding: "0 8px", border: "1px solid #E7D9C0", borderRadius: 8, fontSize: 13 }}
      />
    </div>
  );
}
