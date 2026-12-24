import { useState } from "react";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import { api } from "../api";
import type { StaffRole, StaffUser } from "../types/staff";

export function AdminStaffPage() {
  const queryClient = useQueryClient();
  const { data: staff, isLoading, error } = useQuery<StaffUser[], Error>({
    queryKey: ["admin-staff"],
    queryFn: api.getAdminStaff,
  });

  const [username, setUsername] = useState("");
  const [password, setPassword] = useState("");
  const [role, setRole] = useState<StaffRole>("kitchen");
  const [msg, setMsg] = useState<string | null>(null);

  async function handleCreate(e: React.FormEvent) {
    e.preventDefault();
    setMsg(null);
    try {
      await api.createAdminStaff({ username: username.trim(), password, role });
      setUsername("");
      setPassword("");
      setMsg("Staff account created (forced password change on first login).");
      await queryClient.invalidateQueries({ queryKey: ["admin-staff"] });
    } catch (err) {
      setMsg(err instanceof Error ? err.message : "Could not create staff.");
    }
  }

  return (
    <div style={{ display: "flex", flexDirection: "column", gap: 20 }}>
      <form onSubmit={handleCreate} className="card" style={{ padding: 20 }}>
        <h1 className="section-title">Staff Accounts</h1>
        <div style={{ display: "flex", gap: 10, flexWrap: "wrap", alignItems: "flex-end" }}>
          <div>
            <label htmlFor="new-user" style={{ display: "block", fontSize: 13, color: "#6B5B4A", marginBottom: 4 }}>
              Username
            </label>
            <input
              id="new-user"
              required
              value={username}
              onChange={(e) => setUsername(e.target.value)}
              style={{ height: 40, padding: "0 10px", border: "1px solid #E7D9C0", borderRadius: 8 }}
            />
          </div>
          <div>
            <label htmlFor="new-pass" style={{ display: "block", fontSize: 13, color: "#6B5B4A", marginBottom: 4 }}>
              Temporary password
            </label>
            <input
              id="new-pass"
              type="password"
              required
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              style={{ height: 40, padding: "0 10px", border: "1px solid #E7D9C0", borderRadius: 8 }}
            />
          </div>
          <div>
            <label htmlFor="new-role" style={{ display: "block", fontSize: 13, color: "#6B5B4A", marginBottom: 4 }}>
              Role
            </label>
            <select
              id="new-role"
              value={role}
              onChange={(e) => setRole(e.target.value as StaffRole)}
              style={{ height: 40, padding: "0 10px", border: "1px solid #E7D9C0", borderRadius: 8, backgroundColor: "#FFF" }}
            >
              <option value="kitchen">Kitchen</option>
              <option value="cashier">Cashier</option>
              <option value="owner">Owner</option>
            </select>
          </div>
          <button type="submit" className="btn accent" style={{ height: 40 }}>
            Add staff
          </button>
        </div>
        {msg && <p role="status" style={{ fontSize: 13, color: "#2F5233", marginTop: 10 }}>{msg}</p>}
      </form>

      <div className="card" style={{ padding: 20 }}>
        {isLoading && <p>Loading staff…</p>}
        {error && <p role="alert" style={{ color: "#B5542F" }}>{error.message}</p>}
        {staff && (
          <table style={{ width: "100%", borderCollapse: "collapse", fontSize: 14 }}>
            <thead>
              <tr style={{ textAlign: "left", borderBottom: "1px solid #E7D9C0" }}>
                <th style={{ padding: 8 }}>Username</th>
                <th style={{ padding: 8 }}>Role</th>
                <th style={{ padding: 8 }}>Status</th>
                <th style={{ padding: 8 }}>Actions</th>
              </tr>
            </thead>
            <tbody>
              {staff.map((u) => (
                <tr key={u.id} style={{ borderBottom: "1px solid #F5EBD6" }}>
                  <td style={{ padding: 8 }}>
                    {u.username}
                    {u.must_change_password && (
                      <span style={{ fontSize: 11, color: "#D9822B", marginLeft: 6 }}>
                        (must change pw)
                      </span>
                    )}
                  </td>
                  <td style={{ padding: 8 }}>
                    <select
                      aria-label={`Role for ${u.username}`}
                      value={u.role}
                      onChange={async (e) => {
                        await api.updateAdminStaff(u.id, { role: e.target.value as StaffRole });
                        queryClient.invalidateQueries({ queryKey: ["admin-staff"] });
                      }}
                      style={{ height: 32, border: "1px solid #E7D9C0", borderRadius: 6 }}
                    >
                      <option value="kitchen">Kitchen</option>
                      <option value="cashier">Cashier</option>
                      <option value="owner">Owner</option>
                    </select>
                  </td>
                  <td style={{ padding: 8 }}>{u.is_active ? "Active" : "Disabled"}</td>
                  <td style={{ padding: 8 }}>
                    <button
                      type="button"
                      className="btn"
                      style={{ height: 32, padding: "0 10px", fontSize: 12 }}
                      onClick={async () => {
                        try {
                          await api.updateAdminStaff(u.id, { is_active: !u.is_active });
                          queryClient.invalidateQueries({ queryKey: ["admin-staff"] });
                        } catch (err) {
                          setMsg(err instanceof Error ? err.message : "Action failed.");
                        }
                      }}
                    >
                      {u.is_active ? "Disable" : "Enable"}
                    </button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </div>
    </div>
  );
}
