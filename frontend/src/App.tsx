import { QueryClientProvider } from "@tanstack/react-query";
import {
  BrowserRouter as Router,
  Routes,
  Route,
  Navigate,
  useLocation,
} from "react-router-dom";
import { AnimatePresence, motion } from "framer-motion";
import { useEffect, useState } from "react";
import { api, queryClient } from "./api";
import { MenuPage } from "./pages/Menu";
import { OrdersPage } from "./pages/Orders";
import { ReviewsPage } from "./pages/Reviews";
import { TableEntry } from "./pages/TableEntry";
import { StaffLoginPage } from "./pages/StaffLogin";
import { AdminLayout } from "./pages/AdminLayout";
import { AdminAnalyticsPage } from "./pages/AdminAnalytics";
import { AdminHistoryPage } from "./pages/AdminHistory";
import { AdminMenuPage } from "./pages/AdminMenu";
import { AdminBannersPage } from "./pages/AdminBanners";
import { AdminSettingsPage } from "./pages/AdminSettings";
import { AdminStaffPage } from "./pages/AdminStaff";
import { AdminQrsPage } from "./pages/AdminQrs";
import { Logo } from "./components/Logo";
import { useTableStore } from "./store/table";

/** Stack Recede – page-level enter/exit variants */
const pageVariants = {
  initial: { opacity: 0, scale: 0.98 },
  animate: { opacity: 1, scale: 1, transition: { duration: 0.22, ease: "easeOut" } },
  exit:    { opacity: 0, scale: 0.96, transition: { duration: 0.18, ease: "easeIn" } },
};

/** Wraps a page component with the Stack Recede motion container */
function PageTransition({ children }: { children: React.ReactNode }) {
  return (
    <motion.div
      variants={pageVariants}
      initial="initial"
      animate="animate"
      exit="exit"
      style={{ willChange: "opacity, transform" }}
    >
      {children}
    </motion.div>
  );
}

/** Routes wrapped in AnimatePresence for Stack Recede transitions */
function AppRoutes({ tableNumber }: { tableNumber: number | null }) {
  const location = useLocation();
  return (
    <AnimatePresence mode="popLayout">
      <Routes location={location} key={location.pathname}>
        <Route path="/t/:token" element={<PageTransition><TableEntry /></PageTransition>} />
        <Route
          path="/menu"
          element={
            tableNumber ? (
              <PageTransition><MenuPage /></PageTransition>
            ) : (
              <Navigate to="/" replace />
            )
          }
        />
        <Route
          path="/orders"
          element={
            tableNumber ? (
              <PageTransition><OrdersPage /></PageTransition>
            ) : (
              <Navigate to="/" replace />
            )
          }
        />
        <Route path="/reviews" element={<PageTransition><ReviewsPage /></PageTransition>} />
        <Route path="/staff/login" element={<PageTransition><StaffLoginPage /></PageTransition>} />
        <Route path="/dashboard" element={<AdminLayout />}>
          <Route index element={<AdminAnalyticsPage />} />
          <Route path="history" element={<AdminHistoryPage />} />
          <Route path="menu" element={<AdminMenuPage />} />
          <Route path="banners" element={<AdminBannersPage />} />
          <Route path="settings" element={<AdminSettingsPage />} />
          <Route path="staff" element={<AdminStaffPage />} />
          <Route path="qrs" element={<AdminQrsPage />} />
        </Route>
        <Route
          path="/"
          element={
            tableNumber ? <Navigate to="/menu" replace /> : <PageTransition><TableEntryPrompt /></PageTransition>
          }
        />
      </Routes>
    </AnimatePresence>
  );
}

export default function App() {
  const tableNumber = useTableStore((state) => state.tableNumber);
  const [restoring, setRestoring] = useState(true);

  useEffect(() => {
    if (useTableStore.getState().tableNumber !== null) {
      setRestoring(false);
      return;
    }
    api
      .getTableSession()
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
        <AppRoutes tableNumber={tableNumber} />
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
