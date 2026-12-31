import { useEffect, useRef, useState } from "react";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import { Link } from "react-router-dom";
import { api, API_BASE, formatPrice, resolveBackendUrl } from "../api";
import { useT } from "../lib/i18n";
import { Footer } from "../components/Footer";
import { Header } from "../components/Header";
import { HoldToConfirm } from "../components/HoldToConfirm";
import { OrderSkeleton } from "../components/SkeletonBlock";
import { useTableStore } from "../store/table";
import type { CurrentBillResponse } from "../types/billing";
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
  const t = useT();
  const queryClient = useQueryClient();
  const tableNumber = useTableStore((state) => state.tableNumber);
  const [streamStatus, setStreamStatus] = useState<"connecting" | "live" | "dead">("connecting");
  const [billError, setBillError] = useState<string | null>(null);
  const [payStatus, setPayStatus] = useState<string | null>(null);
  const [requestingBill, setRequestingBill] = useState(false);
  const [whatsappNumber, setWhatsappNumber] = useState("");
  const [whatsappConsent, setWhatsappConsent] = useState(false);
  const [lastEbillUrl, setLastEbillUrl] = useState<string | null>(null);
  const esRef = useRef<EventSource | null>(null);

  const { data: orders, isLoading, error } = useQuery<Order[], Error>({
    queryKey: ["orders"],
    queryFn: api.getOrders,
  });

  const { data: billState } = useQuery<CurrentBillResponse, Error>({
    queryKey: ["bill"],
    queryFn: api.getCurrentBill,
  });

  useEffect(() => {
    if (billState?.ebill_url) {
      setLastEbillUrl(billState.ebill_url);
    }
  }, [billState?.ebill_url]);

  // Server-sent events: kitchen status changes push here, so refresh orders live.
  useEffect(() => {
    if (typeof EventSource === "undefined") {
      setStreamStatus("dead");
      return;
    }
    const es = new EventSource(`${API_BASE}/v1/orders/stream/`, { withCredentials: true });
    esRef.current = es;

    es.onopen = () => setStreamStatus("live");
    es.onerror = () => {
      setStreamStatus("dead");
    };
    es.onmessage = (ev) => {
      try {
        const data = JSON.parse(ev.data);
        if (data.type === "update") {
          if (Array.isArray(data.orders)) {
            queryClient.setQueryData(["orders"], data.orders);
          } else {
            queryClient.invalidateQueries({ queryKey: ["orders"] });
          }
          queryClient.invalidateQueries({ queryKey: ["bill"] });
        }
      } catch {
        // ignore malformed events
      }
    };

    return () => {
      es.close();
      esRef.current = null;
    };
  }, [queryClient]);

  return (
    <div className="app-shell">
      <Header />
      <main className="main">
        <div className="container">
          <h1 className="section-title" style={{ marginBottom: 4 }}>
            {t("yourOrders")}
          </h1>
          <p style={{ color: "#6B5B4A", margin: "0 0 20px" }}>
            {tableNumber ? `Table ${tableNumber}` : ""}
          </p>

          <div
            style={{
              display: "flex",
              alignItems: "center",
              gap: 8,
              marginBottom: 16,
              fontSize: 12,
            }}
          >
            <span
              style={{
                width: 8,
                height: 8,
                borderRadius: "50%",
                backgroundColor:
                  streamStatus === "live"
                    ? "#2F5233"
                    : streamStatus === "dead"
                    ? "#B5542F"
                    : "#D9822B",
              }}
            />
            <span
              style={{ color: "#6B5B4A" }}
            >
              {streamStatus === "live"
                ? "Live updates connected"
                : streamStatus === "dead"
                ? "Live updates reconnecting…"
                : "Connecting…"}
            </span>
          </div>

          {/* Skeleton Handoff – replaces plain loading state */}
          {isLoading && (
            <div>
              <OrderSkeleton />
              <OrderSkeleton />
              <OrderSkeleton />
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
              <div className="state-title">{t("noOrdersYet")}</div>
              <p style={{ margin: "0 0 16px", color: "#6B5B4A" }}>
                Anything you order will show up here.
              </p>
              <Link to="/menu" className="btn accent" style={{ textDecoration: "none" }}>
                {t("browseMenu")}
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
                    {timeFormat.format(new Date(order.created_at))} ·
                    {statusLabel(order.status)}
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
                      {line.note ? ` (${line.note})` : ""}
                    </span>
                    <span className="tabular-nums">{formatPrice(line.line_total_paise)}</span>
                  </li>
                ))}
              </ul>
              {order.note && (
                <p style={{ fontSize: 13, color: "#6B5B4A", margin: "8px 0 0" }}>
                  Note: {order.note}
                </p>
              )}
              {order.cancel_reason && (
                <p style={{ fontSize: 13, color: "#B5542F", margin: "8px 0 0" }}>
                  Cancelled: {order.cancel_reason}
                </p>
              )}
              {/* Hold to Confirm – destructive cancel requires a 700 ms hold */}
              {order.status === "placed" && (
                <HoldToConfirm
                  label="Cancel order"
                  holdDuration={700}
                  onConfirm={async () => {
                    try {
                      await api.cancelOrder(order.id);
                      queryClient.invalidateQueries({ queryKey: ["orders"] });
                    } catch {
                      // ignore; SSE/query will sync
                    }
                  }}
                  style={{ marginTop: 10, color: "#B5542F", borderColor: "#B5542F", height: 36, fontSize: 13 }}
                />
              )}
            </section>
          ))}

          {billState?.bill && (
            <section
              className="card"
              aria-label="Your bill"
              style={{ padding: 18, marginBottom: 18, borderColor: "#D9822B" }}
            >
              <div style={{ borderBottom: "1px solid #E7D9C0", paddingBottom: 10, marginBottom: 12 }}>
                <div style={{ fontFamily: "Georgia, Cambria, serif", fontSize: 18, color: "#2A1F17" }}>
                  {billState.bill.restaurant_name}
                </div>
                <div style={{ fontSize: 13, color: "#6B5B4A" }}>
                  {billState.bill.restaurant_address}
                </div>
                <div style={{ fontSize: 12, color: "#6B5B4A", marginTop: 4 }}>
                  Phone: {billState.bill.restaurant_phone || "Not set"} · Email:{" "}
                  {billState.bill.restaurant_email || "Not set"}
                </div>
                {(billState.bill.gst_number || billState.bill.fssai_number) && (
                  <div style={{ fontSize: 12, color: "#6B5B4A", marginTop: 2 }}>
                    {billState.bill.gst_number ? `GSTIN: ${billState.bill.gst_number} ` : ""}
                    {billState.bill.fssai_number ? `FSSAI: ${billState.bill.fssai_number}` : ""}
                  </div>
                )}
                <div style={{ fontSize: 13, fontWeight: 600, color: "#2A1F17", marginTop: 6 }}>
                  Invoice: {billState.bill.invoice_number}
                </div>
              </div>
              <ul style={{ listStyle: "none", padding: 0, margin: "0 0 12px" }}>
                {billState.bill.lines.map((line, idx) => (
                  <li
                    key={`${line.name}-${idx}`}
                    style={{
                      display: "flex",
                      justifyContent: "space-between",
                      fontSize: 14,
                      padding: "3px 0",
                    }}
                  >
                    <span>
                      {line.quantity} x {line.name}
                    </span>
                    <span className="tabular-nums">{formatPrice(line.line_total_paise)}</span>
                  </li>
                ))}
              </ul>
              <div style={{ borderTop: "1px solid #E7D9C0", paddingTop: 10, fontSize: 14 }}>
                <div style={{ display: "flex", justifyContent: "space-between" }}>
                  <span>Subtotal</span>
                  <span className="tabular-nums">{formatPrice(billState.bill.subtotal_paise)}</span>
                </div>
                {billState.bill.discount_paise > 0 && (
                  <div style={{ display: "flex", justifyContent: "space-between", color: "#2F5233" }}>
                    <span>Discount</span>
                    <span className="tabular-nums">-{formatPrice(billState.bill.discount_paise)}</span>
                  </div>
                )}
                {(billState.bill.cgst_paise > 0 || billState.bill.sgst_paise > 0) && (
                  <>
                    <div style={{ display: "flex", justifyContent: "space-between", color: "#6B5B4A" }}>
                      <span>CGST ({(Number(billState.bill.tax_rate_percent) / 2).toFixed(2)}%)</span>
                      <span className="tabular-nums">{formatPrice(billState.bill.cgst_paise)}</span>
                    </div>
                    <div style={{ display: "flex", justifyContent: "space-between", color: "#6B5B4A" }}>
                      <span>SGST ({(Number(billState.bill.tax_rate_percent) / 2).toFixed(2)}%)</span>
                      <span className="tabular-nums">{formatPrice(billState.bill.sgst_paise)}</span>
                    </div>
                  </>
                )}
                {billState.bill.round_off_paise !== 0 && (
                  <div style={{ display: "flex", justifyContent: "space-between", color: "#6B5B4A" }}>
                    <span>Round-off</span>
                    <span className="tabular-nums">{formatPrice(billState.bill.round_off_paise)}</span>
                  </div>
                )}
                <div
                  style={{
                    display: "flex",
                    justifyContent: "space-between",
                    fontWeight: 700,
                    fontSize: 17,
                    marginTop: 6,
                  }}
                >
                  <span>Total</span>
                  <span className="tabular-nums">{formatPrice(billState.bill.total_paise)}</span>
                </div>
              </div>
              {billState.bill.status === "paid" ? (
                <div
                  role="status"
                  style={{
                    marginTop: 12,
                    padding: "8px 12px",
                    borderRadius: 8,
                    backgroundColor: "#2F5233",
                    color: "#FFFFFF",
                    fontWeight: 600,
                    textAlign: "center",
                  }}
                >
                  Paid — Thank you
                </div>
              ) : (
                <div style={{ marginTop: 12 }}>
                  <button
                    type="button"
                    className="btn accent"
                    style={{ width: "100%" }}
                    onClick={async () => {
                      setPayStatus(null);
                      try {
                        const rzpOrder = await api.createRazorpayOrder(billState.bill!.id);
                        if (!(window as unknown as { Razorpay?: unknown }).Razorpay) {
                          await new Promise<void>((resolve, reject) => {
                            const s = document.createElement("script");
                            s.src = "https://checkout.razorpay.com/v1/checkout.js";
                            s.onload = () => resolve();
                            s.onerror = () => reject(new Error("Could not load Razorpay checkout."));
                            document.body.appendChild(s);
                          });
                        }
                        const Rzp = (window as unknown as {
                          Razorpay: new (opts: Record<string, unknown>) => { open: () => void };
                        }).Razorpay;
                        const instance = new Rzp({
                          key: rzpOrder.key_id,
                          amount: rzpOrder.amount_paise,
                          currency: rzpOrder.currency,
                          name: billState.bill!.restaurant_name,
                          description: `Invoice ${rzpOrder.invoice_number}`,
                          order_id: rzpOrder.order_id,
                          handler: () => {
                            // Never trust client callback alone; wait for webhook confirmation.
                            setPayStatus("Verifying payment with server…");
                            queryClient.invalidateQueries({ queryKey: ["bill"] });
                          },
                        });
                        instance.open();
                      } catch (err) {
                        setPayStatus(
                          err instanceof Error
                            ? err.message
                            : "Online payment unavailable. Please pay at the counter."
                        );
                      }
                    }}
                  >
                    Pay online (UPI / Card)
                  </button>
                  {payStatus && (
                    <p role="status" style={{ fontSize: 13, color: "#6B5B4A", marginTop: 8 }}>
                      {payStatus}
                    </p>
                  )}
                </div>
              )}
              {(billState.ebill_url || lastEbillUrl) && (
                <div style={{ marginTop: 10 }}>
                  <a
                    href={resolveBackendUrl(billState.ebill_url || lastEbillUrl)}
                    target="_blank"
                    rel="noopener noreferrer"
                    className="btn"
                    style={{ width: "100%", textDecoration: "none" }}
                  >
                    Download PDF e-bill
                  </a>
                </div>
              )}
            </section>
          )}

          {!billState?.bill && lastEbillUrl && (
            <div className="card" style={{ padding: 14, marginBottom: 16 }}>
              <p style={{ margin: "0 0 10px", fontWeight: 600, color: "#2F5233" }}>
                Payment received — Thank you for dining with us.
              </p>
              <a
                href={resolveBackendUrl(lastEbillUrl)}
                target="_blank"
                rel="noopener noreferrer"
                className="btn"
                style={{ textDecoration: "none" }}
              >
                {t("downloadPdf")}
              </a>
            </div>
          )}

          {billState?.bill_requested && !billState?.bill && (
            <div
              role="status"
              className="card"
              style={{ padding: 14, marginBottom: 16, borderColor: "#D9822B", backgroundColor: "#FFF9F0" }}
            >
              <strong>{t("billRequestedBanner")}</strong>
            </div>
          )}

          {orders &&
            orders.some((o) => o.status !== "cancelled") &&
            !billState?.bill_requested && (
              <div className="card" style={{ padding: 14, marginBottom: 18 }}>
                <div style={{ marginBottom: 10 }}>
                  <label
                    htmlFor="whatsapp-number"
                    style={{ display: "block", fontSize: 13, color: "#6B5B4A", marginBottom: 4 }}
                  >
                    WhatsApp number (optional, 10-digit Indian mobile)
                  </label>
                  <input
                    id="whatsapp-number"
                    type="tel"
                    inputMode="numeric"
                    maxLength={15}
                    placeholder="e.g. 9876543210"
                    value={whatsappNumber}
                    onChange={(e) => setWhatsappNumber(e.target.value)}
                    style={{
                      width: "100%",
                      height: 40,
                      padding: "0 10px",
                      border: "1px solid #E7D9C0",
                      borderRadius: 8,
                      fontFamily: "inherit",
                      fontSize: 14,
                    }}
                  />
                </div>
                <label
                  style={{
                    display: "flex",
                    alignItems: "center",
                    gap: 8,
                    fontSize: 13,
                    color: "#2A1F17",
                    marginBottom: 12,
                  }}
                >
                  <input
                    type="checkbox"
                    checked={whatsappConsent}
                    onChange={(e) => setWhatsappConsent(e.target.checked)}
                  />
                  {t("sendBillWhatsapp")}
                </label>
                <button
                  type="button"
                  className="btn accent"
                  disabled={requestingBill}
                  onClick={async () => {
                    setRequestingBill(true);
                    setBillError(null);
                    try {
                      await api.requestBill({
                        whatsapp_number: whatsappNumber.trim(),
                        whatsapp_consent: whatsappConsent,
                      });
                      await queryClient.invalidateQueries({ queryKey: ["bill"] });
                    } catch (err) {
                      setBillError(err instanceof Error ? err.message : "Could not request bill.");
                    } finally {
                      setRequestingBill(false);
                    }
                  }}
                >
                  {requestingBill ? t("requestingBill") : t("requestBill")}
                </button>
                {billError && (
                  <p role="alert" style={{ color: "#B5542F", fontSize: 13, marginTop: 6 }}>
                    {billError}
                  </p>
                )}
              </div>
            )}

          {orders && orders.length > 0 && (
            <Link to="/menu" className="btn" style={{ textDecoration: "none" }}>
              {t("backToMenu")}
            </Link>
          )}
        </div>
      </main>
      <Footer />
    </div>
  );
}
