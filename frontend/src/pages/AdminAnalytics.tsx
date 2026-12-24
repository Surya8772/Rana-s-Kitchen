import { useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { api, formatPrice } from "../api";
import type { AnalyticsPeriod, DashboardAnalytics } from "../types/staff";

export function AdminAnalyticsPage() {
  const [period, setPeriod] = useState<AnalyticsPeriod>("daily");
  const { data, isLoading, error } = useQuery<DashboardAnalytics, Error>({
    queryKey: ["admin-analytics", period],
    queryFn: () => api.getAdminAnalytics(period),
  });

  if (isLoading) return <p>Loading analytics…</p>;
  if (error) return <p role="alert" style={{ color: "#B5542F" }}>{error.message}</p>;
  if (!data) return null;

  const maxTrend = Math.max(1, ...data.trends.map((t) => t.revenue_paise));

  return (
    <div style={{ display: "flex", flexDirection: "column", gap: 20 }}>
      <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fit, minmax(180px, 1fr))", gap: 14 }}>
        <KpiCard label="Today's Revenue" value={formatPrice(data.today.revenue_paise)} />
        <KpiCard label="Today's Orders" value={String(data.today.order_count)} />
        <KpiCard label="Today's Bills" value={String(data.today.bill_count)} />
        <KpiCard label="Average Bill" value={formatPrice(data.today.avg_bill_paise)} />
      </div>

      <section className="card" style={{ padding: 20 }} aria-label="Revenue trend">
        <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", gap: 12, flexWrap: "wrap", marginBottom: 14 }}>
          <h2 className="section-title" style={{ fontSize: 20, margin: 0 }}>Revenue Trend</h2>
          <div style={{ display: "flex", gap: 8 }}>
            {(["daily", "weekly", "monthly"] as AnalyticsPeriod[]).map((p) => (
              <button
                key={p}
                type="button"
                className={`filter-chip ${period === p ? "active" : ""}`}
                onClick={() => setPeriod(p)}
              >
                {p.charAt(0).toUpperCase() + p.slice(1)}
              </button>
            ))}
          </div>
        </div>

        {data.trends.length === 0 ? (
          <p style={{ color: "#6B5B4A", margin: 0 }}>No paid bills in this period yet.</p>
        ) : (
          <>
            <svg
              role="img"
              aria-label={`Revenue trend bar chart (${period})`}
              viewBox={`0 0 ${Math.max(300, data.trends.length * 48)} 140`}
              style={{ width: "100%", height: 150, display: "block", marginBottom: 12 }}
            >
              {data.trends.map((t, idx) => {
                const barH = Math.max(4, Math.round((t.revenue_paise / maxTrend) * 100));
                const x = idx * 48 + 10;
                const y = 110 - barH;
                return (
                  <g key={t.period}>
                    <rect x={x} y={y} width={28} height={barH} rx={4} fill="#D9822B" />
                    <text x={x + 14} y={130} textAnchor="middle" fontSize={10} fill="#6B5B4A">
                      {t.period.slice(5)}
                    </text>
                  </g>
                );
              })}
            </svg>
            <table style={{ width: "100%", borderCollapse: "collapse", fontSize: 13 }}>
              <thead>
                <tr style={{ textAlign: "left", borderBottom: "1px solid #E7D9C0" }}>
                  <th style={{ padding: 6 }}>Period</th>
                  <th style={{ padding: 6 }}>Bills</th>
                  <th style={{ padding: 6, textAlign: "right" }}>Revenue</th>
                </tr>
              </thead>
              <tbody>
                {data.trends.map((t) => (
                  <tr key={t.period} style={{ borderBottom: "1px solid #F5EBD6" }}>
                    <td style={{ padding: 6 }}>{t.period}</td>
                    <td style={{ padding: 6 }}>{t.bill_count}</td>
                    <td className="tabular-nums" style={{ padding: 6, textAlign: "right" }}>
                      {formatPrice(t.revenue_paise)}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </>
        )}
      </section>

      <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fit, minmax(280px, 1fr))", gap: 16 }}>
        <SimpleTable
          title="Revenue by Category"
          headers={["Category", "Qty", "Revenue"]}
          rows={data.revenue_by_category.map((c) => [c.category, String(c.quantity), formatPrice(c.revenue_paise)])}
        />
        <SimpleTable
          title="Payment Method Split"
          headers={["Method", "Count", "Amount"]}
          rows={data.payment_split.map((p) => [p.method, String(p.count), formatPrice(p.amount_paise)])}
        />
        <SimpleTable
          title="Top Items"
          headers={["Item", "Qty", "Revenue"]}
          rows={data.top_items.map((i) => [i.name, String(i.quantity), formatPrice(i.revenue_paise)])}
        />
        <SimpleTable
          title="Bottom Items"
          headers={["Item", "Qty", "Revenue"]}
          rows={data.bottom_items.map((i) => [i.name, String(i.quantity), formatPrice(i.revenue_paise)])}
        />
        <SimpleTable
          title="Peak Hours (IST)"
          headers={["Hour", "Orders", "Revenue"]}
          rows={data.peak_hours.map((h) => [`${String(h.hour).padStart(2, "0")}:00`, String(h.order_count), formatPrice(h.revenue_paise)])}
        />
      </div>
    </div>
  );
}

function KpiCard({ label, value }: { label: string; value: string }) {
  return (
    <div className="card" style={{ padding: 16 }}>
      <div style={{ fontSize: 13, color: "#6B5B4A", marginBottom: 4 }}>{label}</div>
      <div className="tabular-nums" style={{ fontFamily: "Georgia, Cambria, serif", fontSize: 24, color: "#2A1F17" }}>
        {value}
      </div>
    </div>
  );
}

function SimpleTable({
  title,
  headers,
  rows,
}: {
  title: string;
  headers: string[];
  rows: string[][];
}) {
  return (
    <section className="card" style={{ padding: 16 }}>
      <h3 style={{ fontFamily: "Georgia, Cambria, serif", fontSize: 17, margin: "0 0 10px" }}>{title}</h3>
      {rows.length === 0 ? (
        <p style={{ fontSize: 13, color: "#6B5B4A", margin: 0 }}>No data yet.</p>
      ) : (
        <table style={{ width: "100%", borderCollapse: "collapse", fontSize: 13 }}>
          <thead>
            <tr style={{ textAlign: "left", borderBottom: "1px solid #E7D9C0" }}>
              {headers.map((h) => (
                <th key={h} style={{ padding: 6 }}>{h}</th>
              ))}
            </tr>
          </thead>
          <tbody>
            {rows.map((r, i) => (
              <tr key={i} style={{ borderBottom: "1px solid #F5EBD6" }}>
                {r.map((cell, ci) => (
                  <td key={ci} style={{ padding: 6 }}>{cell}</td>
                ))}
              </tr>
            ))}
          </tbody>
        </table>
      )}
    </section>
  );
}
