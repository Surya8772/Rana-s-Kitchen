import { QueryClientProvider } from "@tanstack/react-query";
import {
  BrowserRouter as Router,
  Routes,
  Route,
  Navigate,
} from "react-router-dom";
import { useEffect, useState } from "react";
import { queryClient } from "./api";
import { MenuPage } from "./pages/Menu";
import { OrdersPage } from "./pages/Orders";
import { TableEntry } from "./pages/TableEntry";
import { TableBadge } from "./components/TableBadge";
import { Logo } from "./components/Logo";
import { useTableStore } from "./store/table";

export default function App() {
  const tableNumber = useTableStore((state) => state.tableNumber);
  const [restoring, setRestoring] = useState(true);

  // The session cookie survives a refresh, so rehydrate the table context from it.
  useEffect(() => {
    if (useTableStore.getState().tableNumber !== null) {
      setRestoring(false);
      return;
    }
    fetch("/api/v1/sessions/me/")
      .then((res) => (res.ok ? res.json() : null))
      .then((data) => {
        if (data) {
          useTableStore
            .getState()
            .setTable(data.table_number, "", "", String(data.id));
        }
      })
      .catch(() => undefined)
      .finally(() => setRestoring(false));
  }, []);

  if (restoring) {
    return <p style={{ padding: 24, color: "#6B5B4A" }}>Loading</p>;
  }

  return (
    <QueryClientProvider client={queryClient}>
      <Router>
        <TableBadge />
        <Routes>
          <Route path="/t/:token" element={<TableEntry />} />
          <Route
            path="/menu"
            element={
              tableNumber ? (
                <MenuPage />
              ) : (
                <Navigate to="/" replace />
              )
            }
          />
          <Route
            path="/orders"
            element={
              tableNumber ? (
                <OrdersPage />
              ) : (
                <Navigate to="/" replace />
              )
            }
          />
          <Route
            path="/"
            element={
              tableNumber ? <Navigate to="/menu" replace /> : <TableEntryPrompt />
            }
          />
        </Routes>
      </Router>
    </QueryClientProvider>
  );
}

function TableEntryPrompt() {
  return (
    <div style={{ padding: 24, textAlign: "center" }}>
      <div style={{ display: "flex", justifyContent: "center", marginBottom: 12 }}>
        <Logo size={56} />
      </div>
      <h1 style={{ fontFamily: "Georgia, Cambria, serif", fontSize: 24, color: "#2A1F17" }}>
        RANA's Kitchen
      </h1>
      <p style={{ color: "#6B5B4A", margin: 12 }}>
        Please scan a table QR code to begin ordering.
      </p>
    </div>
  );
}
