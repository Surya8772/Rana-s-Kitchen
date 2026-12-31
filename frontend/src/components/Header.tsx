import { useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { Link } from "react-router-dom";
import { api } from "../api";
import { useLangStore, useT } from "../lib/i18n";
import { Logo } from "./Logo";
import { TableBadge } from "./TableBadge";
import { OriginAwareMenu, MenuAction } from "./OriginAwareMenu";
import { useTableStore } from "../store/table";

export function Header() {
  const { data: restaurant } = useQuery({
    queryKey: ["restaurant"],
    queryFn: api.getRestaurant,
  });
  const tableNumber = useTableStore((state) => state.tableNumber);
  const { lang, toggle } = useLangStore();
  const t = useT();
  const [waiterMsg, setWaiterMsg] = useState<string | null>(null);
  const [calling, setCalling] = useState(false);

  const name = restaurant?.name || "RANA's Kitchen";

  async function handleCallWaiter() {
    if (calling) return;
    setCalling(true);
    setWaiterMsg(null);
    try {
      await api.callWaiter();
      setWaiterMsg(t("waiterNotified"));
    } catch (err) {
      setWaiterMsg(err instanceof Error ? err.message : "Please wait before calling again.");
    } finally {
      setCalling(false);
    }
  }

  return (
    <header className="header">
      <div className="header-inner">
        <div style={{ display: "inline-flex", alignItems: "center", gap: 8, flexWrap: "wrap" }}>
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
          <TableBadge />
        </div>
        {tableNumber && (
          <div style={{ marginLeft: "auto", display: "flex", alignItems: "center", gap: 6 }}>
            {waiterMsg && (
              <span role="status" style={{ fontSize: 12, color: "#2F5233", fontWeight: 600 }}>
                {waiterMsg}
              </span>
            )}
            <button
              type="button"
              className="btn"
              onClick={toggle}
              aria-label="Switch language"
              style={{ padding: "0 10px", fontSize: 12 }}
            >
              {lang === "en" ? "हिन्दी" : "EN"}
            </button>
            {/* Origin-Aware Menu for waiter actions */}
            <OriginAwareMenu
              trigger={
                <button
                  type="button"
                  className="btn"
                  disabled={calling}
                  aria-label="Waiter actions"
                  style={{ padding: "0 10px", fontSize: 12 }}
                >
                  {calling ? t("calling") : t("callWaiter")} ▾
                </button>
              }
              align="right"
            >
              <MenuAction onClick={handleCallWaiter}>{t("callWaiter")}</MenuAction>
            </OriginAwareMenu>
            <Link
              to="/orders"
              className="btn"
              style={{ textDecoration: "none", padding: "0 10px", fontSize: 12 }}
            >
              {t("orders")}
            </Link>
            <Link
              to="/reviews"
              className="btn"
              style={{ textDecoration: "none", padding: "0 10px", fontSize: 12 }}
            >
              {t("reviews")}
            </Link>
          </div>
        )}
      </div>
    </header>
  );
}
