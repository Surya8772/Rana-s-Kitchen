import { useState } from "react";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import { Link, Navigate, Outlet, useLocation, useNavigate } from "react-router-dom";
import { api, API_BASE } from "../api";
import { Logo } from "../components/Logo";
import type { StaffUser } from "../types/staff";

const KITCHEN_URL = `${API_BASE.replace(/\/api\/?$/, "")}/kitchen/`;
export function AdminLayout() {
  const navigate = useNavigate();
  const location = useLocation();
  const queryClient = useQueryClient();
  const { data: user, isLoading, error } = useQuery<StaffUser, Error>({
    queryKey: ["staff-me"],
    queryFn: api.staffMe,
    retry: false,
  });

  if (isLoading) {
    return <p style={{ padding: 24, color: "#6B5B4A" }}>Loading dashboard…</p>;
  }

  if (error || !user) {
    return <Navigate to="/staff/login" replace />;
  }

  if (user.must_change_password) {
    return (
      <ForcePasswordChange
        username={user.username}
        onSuccess={() => queryClient.invalidateQueries({ queryKey: ["staff-me"] })}
      />
    );
  }

  const isOwner = user.role === "owner";

  async function handleLogout() {
    await api.staffLogout();
    queryClient.removeQueries({ queryKey: ["staff-me"] });
    navigate("/staff/login");
  }

  return (
    <div style={{ minHeight: "100vh", display: "flex", flexDirection: "column", backgroundColor: "#FAF3E8" }}>
      <header
        style={{
          backgroundColor: "#FFFFFF",
          borderBottom: "1px solid #E7D9C0",
          padding: "12px 20px",
          display: "flex",
          alignItems: "center",
          gap: 16,
          flexWrap: "wrap",
        }}
      >
        <div style={{ display: "inline-flex", alignItems: "center", gap: 8, fontFamily: "Georgia, Cambria, serif", fontSize: 18 }}>
          <Logo size={26} />
          RANA&apos;s Kitchen
        </div>
        <nav aria-label="Admin navigation" style={{ display: "flex", gap: 10, flexWrap: "wrap" }}>
          <Link
            to="/dashboard"
            className={`filter-chip ${location.pathname === "/dashboard" ? "active" : ""}`}
            style={{ display: "inline-flex", alignItems: "center", textDecoration: "none" }}
          >
            Overview
          </Link>
          {isOwner && (
            <>
              <Link
                to="/dashboard/history"
                className={`filter-chip ${location.pathname === "/dashboard/history" ? "active" : ""}`}
                style={{ display: "inline-flex", alignItems: "center", textDecoration: "none" }}
              >
                History
              </Link>
              <Link
                to="/dashboard/menu"
                className={`filter-chip ${location.pathname === "/dashboard/menu" ? "active" : ""}`}
                style={{ display: "inline-flex", alignItems: "center", textDecoration: "none" }}
              >
                Menu
              </Link>
              <Link
                to="/dashboard/banners"
                className={`filter-chip ${location.pathname === "/dashboard/banners" ? "active" : ""}`}
                style={{ display: "inline-flex", alignItems: "center", textDecoration: "none" }}
              >
                Banners
              </Link>
              <Link
                to="/dashboard/settings"
                className={`filter-chip ${location.pathname === "/dashboard/settings" ? "active" : ""}`}
                style={{ display: "inline-flex", alignItems: "center", textDecoration: "none" }}
              >
                Settings
              </Link>
              <Link
                to="/dashboard/staff"
                className={`filter-chip ${location.pathname === "/dashboard/staff" ? "active" : ""}`}
                style={{ display: "inline-flex", alignItems: "center", textDecoration: "none" }}
              >
                Staff
              </Link>
            </>
          )}
          <a
            href={KITCHEN_URL}
            className="filter-chip"
            style={{ display: "inline-flex", alignItems: "center", textDecoration: "none" }}
          >
            Kitchen &amp; Counter
          </a>
          {isOwner && (
            <Link
              to="/dashboard/qrs"
              className={`filter-chip ${location.pathname === "/dashboard/qrs" ? "active" : ""}`}
              style={{ display: "inline-flex", alignItems: "center", textDecoration: "none" }}
            >
              QRs
            </Link>
          )}
        </nav>
        <div style={{ marginLeft: "auto", display: "flex", alignItems: "center", gap: 10 }}>
          <span style={{ fontSize: 13, color: "#6B5B4A" }}>
            {user.username} ({user.role})
          </span>
          <button type="button" className="btn" style={{ height: 36, padding: "0 12px", fontSize: 13 }} onClick={handleLogout}>
            Sign out
          </button>
        </div>
      </header>
      <main style={{ flex: 1, maxWidth: 960, width: "100%", margin: "0 auto", padding: 20 }}>
        <Outlet context={user} />
      </main>
    </div>
  );
}

export function AdminOverview() {
  return (
    <div style={{ display: "flex", flexDirection: "column", gap: 16 }}>
      <div className="card" style={{ padding: 20 }}>
        <h1 className="section-title" style={{ marginBottom: 8 }}>Admin Dashboard</h1>
        <p style={{ color: "#6B5B4A", margin: "0 0 14px" }}>
          Manage restaurant settings, staff accounts, history, and live operations.
        </p>
        <div style={{ display: "flex", gap: 10, flexWrap: "wrap" }}>
          <Link to="/dashboard/history" className="btn accent" style={{ textDecoration: "none" }}>
            History &amp; CSV
          </Link>
          <Link to="/dashboard/settings" className="btn" style={{ textDecoration: "none" }}>
            Settings
          </Link>
          <Link to="/dashboard/staff" className="btn" style={{ textDecoration: "none" }}>
            Staff
          </Link>
          <a href={KITCHEN_URL} className="btn" style={{ textDecoration: "none" }}>
            Kitchen &amp; Counter
          </a>
        </div>
      </div>
    </div>
  );
}

function ForcePasswordChange({
  username,
  onSuccess,
}: {
  username: string;
  onSuccess: () => void;
}) {
  const [currentPassword, setCurrentPassword] = useState("");
  const [newPassword, setNewPassword] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [saving, setSaving] = useState(false);

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    setSaving(true);
    setError(null);
    try {
      await api.staffChangePassword(currentPassword, newPassword);
      onSuccess();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not change password.");
    } finally {
      setSaving(false);
    }
  }

  return (
    <div style={{ minHeight: "100vh", display: "flex", alignItems: "center", justifyContent: "center", padding: 20 }}>
      <form onSubmit={handleSubmit} className="card" style={{ width: "100%", maxWidth: 400, padding: 24 }}>
        <h1 style={{ fontFamily: "Georgia, Cambria, serif", fontSize: 22, marginBottom: 8 }}>
          Change password required
        </h1>
        <p style={{ fontSize: 14, color: "#6B5B4A", margin: "0 0 16px" }}>
          Signed in as <strong>{username}</strong>. Please set a new password before continuing.
        </p>
        <div style={{ marginBottom: 12 }}>
          <label htmlFor="cur-pw" style={{ display: "block", fontSize: 14, marginBottom: 4 }}>
            Current password
          </label>
          <input
            id="cur-pw"
            type="password"
            required
            value={currentPassword}
            onChange={(e) => setCurrentPassword(e.target.value)}
            style={{ width: "100%", height: 40, padding: "0 10px", border: "1px solid #E7D9C0", borderRadius: 8 }}
          />
        </div>
        <div style={{ marginBottom: 16 }}>
          <label htmlFor="new-pw" style={{ display: "block", fontSize: 14, marginBottom: 4 }}>
            New password
          </label>
          <input
            id="new-pw"
            type="password"
            required
            value={newPassword}
            onChange={(e) => setNewPassword(e.target.value)}
            style={{ width: "100%", height: 40, padding: "0 10px", border: "1px solid #E7D9C0", borderRadius: 8 }}
          />
        </div>
        {error && <p role="alert" style={{ color: "#B5542F", fontSize: 13 }}>{error}</p>}
        <button type="submit" className="btn accent" style={{ width: "100%" }} disabled={saving}>
          {saving ? "Updating…" : "Update password"}
        </button>
      </form>
    </div>
  );
}
