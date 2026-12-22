import { QueryClientProvider } from "@tanstack/react-query";
import {
  BrowserRouter as Router,
  Routes,
  Route,
  Navigate,
} from "react-router-dom";
import { queryClient } from "./api";
import { MenuPage } from "./pages/Menu";
import { TableEntry } from "./pages/TableEntry";
import { TableBadge } from "./components/TableBadge";
import { useTableStore } from "./store/table";
import { useEffect } from "react";

export default function App() {
  const tableNumber = useTableStore((state) => state.tableNumber);

  // Redirect root to menu if a table session exists, otherwise show a prompt
  useEffect(() => {}, []);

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
      <h1 style={{ fontFamily: "Georgia, Cambria, serif", fontSize: 24, color: "#2A1F17" }}>
        RANA's Kitchen
      </h1>
      <p style={{ color: "#6B5B4A", margin: 12 }}>
        Please scan a table QR code to begin ordering.
      </p>
    </div>
  );
}
