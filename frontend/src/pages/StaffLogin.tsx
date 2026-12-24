import { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import { api } from "../api";
import { Logo } from "../components/Logo";

export function StaffLoginPage() {
  const navigate = useNavigate();
  const [username, setUsername] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);

  useEffect(() => {
    // Ensure csrftoken cookie is set before login POST.
    fetch("/api/v1/staff/login/").catch(() => undefined);
  }, []);

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    if (submitting) return;
    setSubmitting(true);
    setError(null);
    try {
      await api.staffLogin(username.trim(), password);
      navigate("/dashboard");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Sign in failed.");
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <div style={{ minHeight: "100vh", display: "flex", alignItems: "center", justifyContent: "center", padding: 20 }}>
      <form
        onSubmit={handleSubmit}
        className="card"
        style={{ width: "100%", maxWidth: 380, padding: 24 }}
      >
        <div style={{ display: "flex", alignItems: "center", gap: 10, marginBottom: 16 }}>
          <Logo size={32} />
          <h1 style={{ fontFamily: "Georgia, Cambria, serif", fontSize: 22, color: "#2A1F17" }}>
            Staff sign in
          </h1>
        </div>
        <div style={{ marginBottom: 14 }}>
          <label htmlFor="staff-username" style={{ display: "block", fontSize: 14, marginBottom: 4 }}>
            Username
          </label>
          <input
            id="staff-username"
            type="text"
            autoComplete="username"
            required
            value={username}
            onChange={(e) => setUsername(e.target.value)}
            style={{ width: "100%", height: 42, padding: "0 10px", border: "1px solid #E7D9C0", borderRadius: 8 }}
          />
        </div>
        <div style={{ marginBottom: 18 }}>
          <label htmlFor="staff-password" style={{ display: "block", fontSize: 14, marginBottom: 4 }}>
            Password
          </label>
          <input
            id="staff-password"
            type="password"
            autoComplete="current-password"
            required
            value={password}
            onChange={(e) => setPassword(e.target.value)}
            style={{ width: "100%", height: 42, padding: "0 10px", border: "1px solid #E7D9C0", borderRadius: 8 }}
          />
        </div>
        {error && (
          <p role="alert" style={{ color: "#B5542F", fontSize: 14, margin: "0 0 12px" }}>
            {error}
          </p>
        )}
        <button type="submit" className="btn accent" style={{ width: "100%" }} disabled={submitting}>
          {submitting ? "Signing in…" : "Sign in"}
        </button>
      </form>
    </div>
  );
}
