import { useEffect, useState } from "react";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import { api } from "../api";
import type { AdminSettings } from "../types/staff";

export function AdminSettingsPage() {
  const queryClient = useQueryClient();
  const { data, isLoading, error } = useQuery<AdminSettings, Error>({
    queryKey: ["admin-settings"],
    queryFn: api.getAdminSettings,
  });

  const [form, setForm] = useState<AdminSettings | null>(null);
  const [statusMsg, setStatusMsg] = useState<string | null>(null);
  const [saving, setSaving] = useState(false);

  useEffect(() => {
    if (data) setForm(data);
  }, [data]);

  if (isLoading) return <p>Loading settings…</p>;
  if (error) return <p role="alert" style={{ color: "#B5542F" }}>{error.message}</p>;
  if (!form) return null;

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    if (!form || saving) return;
    setSaving(true);
    setStatusMsg(null);
    try {
      const updated = await api.updateAdminSettings(form);
      setForm(updated);
      await queryClient.invalidateQueries({ queryKey: ["restaurant"] });
      setStatusMsg("Settings saved.");
    } catch (err) {
      setStatusMsg(err instanceof Error ? err.message : "Could not save settings.");
    } finally {
      setSaving(false);
    }
  }

  return (
    <form onSubmit={handleSubmit} className="card" style={{ padding: 24 }}>
      <h1 className="section-title">Restaurant Settings</h1>
      <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fit, minmax(260px, 1fr))", gap: 14 }}>
        <Field label="Restaurant name" value={form.name} onChange={(v) => setForm({ ...form, name: v })} required />
        <Field label="Tagline" value={form.tagline} onChange={(v) => setForm({ ...form, tagline: v })} />
        <Field label="Address" value={form.address} onChange={(v) => setForm({ ...form, address: v })} required />
        <Field label="Phone" value={form.phone || ""} onChange={(v) => setForm({ ...form, phone: v || null })} />
        <Field label="Email" type="email" value={form.email || ""} onChange={(v) => setForm({ ...form, email: v || null })} />
        <Field label="GSTIN" value={form.gst_number || ""} onChange={(v) => setForm({ ...form, gst_number: v || null })} />
        <Field label="FSSAI number" value={form.fssai_number || ""} onChange={(v) => setForm({ ...form, fssai_number: v || null })} />
        <Field
          label="Total GST rate (%)"
          type="number"
          value={form.gst_rate_percent || ""}
          onChange={(v) => setForm({ ...form, gst_rate_percent: v || null })}
        />
        <Field
          label="Active tables (1-50)"
          type="number"
          value={String(form.table_count)}
          onChange={(v) => setForm({ ...form, table_count: Number(v) || 1 })}
        />
        <Field
          label="Session idle timeout (minutes)"
          type="number"
          value={String(form.default_idle_timeout_minutes)}
          onChange={(v) => setForm({ ...form, default_idle_timeout_minutes: Number(v) || 240 })}
        />
      </div>

      <div style={{ display: "flex", gap: 20, marginTop: 16, flexWrap: "wrap" }}>
        <label style={{ display: "flex", alignItems: "center", gap: 8, fontSize: 14 }}>
          <input
            type="checkbox"
            checked={form.gst_inclusive}
            onChange={(e) => setForm({ ...form, gst_inclusive: e.target.checked })}
          />
          Prices are GST-inclusive
        </label>
        <label style={{ display: "flex", alignItems: "center", gap: 8, fontSize: 14 }}>
          <input
            type="checkbox"
            checked={form.table_pin_enabled}
            onChange={(e) => setForm({ ...form, table_pin_enabled: e.target.checked })}
          />
          Require 4-digit table PIN
        </label>
      </div>

      {statusMsg && (
        <p role="status" style={{ marginTop: 12, fontSize: 14, color: "#2F5233", fontWeight: 600 }}>
          {statusMsg}
        </p>
      )}

      <button type="submit" className="btn accent" style={{ marginTop: 16 }} disabled={saving}>
        {saving ? "Saving…" : "Save settings"}
      </button>
    </form>
  );
}

function Field({
  label,
  value,
  onChange,
  type = "text",
  required = false,
}: {
  label: string;
  value: string;
  onChange: (v: string) => void;
  type?: string;
  required?: boolean;
}) {
  return (
    <div>
      <label style={{ display: "block", fontSize: 13, color: "#6B5B4A", marginBottom: 4 }}>
        {label}
      </label>
      <input
        type={type}
        step={type === "number" ? "0.01" : undefined}
        required={required}
        value={value}
        onChange={(e) => onChange(e.target.value)}
        style={{ width: "100%", height: 40, padding: "0 10px", border: "1px solid #E7D9C0", borderRadius: 8 }}
      />
    </div>
  );
}
