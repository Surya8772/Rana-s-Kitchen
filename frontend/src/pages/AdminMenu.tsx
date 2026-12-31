import { useState } from "react";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import { api, formatPrice } from "../api";
import { ScrollButtons } from "../components/ScrollButtons";
import type { AdminMenuCategory, AdminMenuItem } from "../types/staff";

export function AdminMenuPage() {
  const queryClient = useQueryClient();
  const { data, isLoading, error } = useQuery({
    queryKey: ["admin-menu"],
    queryFn: api.getAdminMenu,
  });

  const [newCatName, setNewCatName] = useState("");
  const [newItem, setNewItem] = useState({
    category_id: 0,
    name: "",
    description: "",
    price_rupees: "",
    spice_level: 0,
    is_jain_friendly: false,
  });
  const [editing, setEditing] = useState<AdminMenuItem | null>(null);
  const [editPriceRupees, setEditPriceRupees] = useState("");
  const [bulkPct, setBulkPct] = useState("10");
  const [bulkCatId, setBulkCatId] = useState<number | undefined>(undefined);
  const [bulkPreview, setBulkPreview] = useState<
    { id: number; name: string; old_price_paise: number; new_price_paise: number }[] | null
  >(null);
  const [dragId, setDragId] = useState<number | null>(null);
  const [msg, setMsg] = useState<string | null>(null);

  if (isLoading) return <p>Loading menu manager…</p>;
  if (error) return <p role="alert" style={{ color: "#B5542F" }}>{error.message}</p>;
  if (!data) return null;

  const refresh = () => {
    queryClient.invalidateQueries({ queryKey: ["admin-menu"] });
    queryClient.invalidateQueries({ queryKey: ["menu"] });
  };

  async function handleReorder(cat: AdminMenuCategory, targetId: number) {
    if (dragId === null || dragId === targetId) return;
    const ids = cat.items.map((i) => i.id);
    const fromIdx = ids.indexOf(dragId);
    const toIdx = ids.indexOf(targetId);
    if (fromIdx === -1 || toIdx === -1) return;
    ids.splice(fromIdx, 1);
    ids.splice(toIdx, 0, dragId);
    setDragId(null);
    await api.reorderMenuItems(ids);
    refresh();
  }

  return (
    <div style={{ display: "flex", flexDirection: "column", gap: 20 }}>
      {msg && (
        <div role="status" className="card" style={{ padding: 12, borderColor: "#2F5233", color: "#2F5233", fontWeight: 600 }}>
          {msg}
        </div>
      )}

      <section className="card" style={{ padding: 18 }}>
        <h1 className="section-title" style={{ marginBottom: 12 }}>Menu &amp; Pricing Manager</h1>
        <form
          onSubmit={async (e) => {
            e.preventDefault();
            if (!newCatName.trim()) return;
            await api.createAdminCategory({ name: newCatName.trim() });
            setNewCatName("");
            setMsg("Category created.");
            refresh();
          }}
          style={{ display: "flex", gap: 10, flexWrap: "wrap", alignItems: "center", marginBottom: 14 }}
        >
          <input
            placeholder="New category name"
            value={newCatName}
            onChange={(e) => setNewCatName(e.target.value)}
            style={{ height: 40, padding: "0 10px", border: "1px solid #E7D9C0", borderRadius: 8 }}
          />
          <button type="submit" className="btn">Add category</button>
        </form>

        <form
          onSubmit={async (e) => {
            e.preventDefault();
            const catId = newItem.category_id || data.categories[0]?.id;
            const paise = Math.round(Number(newItem.price_rupees) * 100);
            if (!catId || !newItem.name.trim() || !paise || paise <= 0) return;
            await api.createAdminMenuItem({
              category_id: catId,
              name: newItem.name.trim(),
              description: newItem.description.trim(),
              price_paise: paise,
              spice_level: newItem.spice_level,
              is_jain_friendly: newItem.is_jain_friendly,
            });
            setNewItem({ category_id: catId, name: "", description: "", price_rupees: "", spice_level: 0, is_jain_friendly: false });
            setMsg("Item added.");
            refresh();
          }}
          style={{ display: "flex", gap: 8, flexWrap: "wrap", alignItems: "center" }}
        >
          <select
            value={newItem.category_id || data.categories[0]?.id || ""}
            onChange={(e) => setNewItem({ ...newItem, category_id: Number(e.target.value) })}
            style={{ height: 40, border: "1px solid #E7D9C0", borderRadius: 8, backgroundColor: "#FFF" }}
          >
            {data.categories.map((c) => (
              <option key={c.id} value={c.id}>{c.name}</option>
            ))}
          </select>
          <input
            placeholder="Item name"
            required
            value={newItem.name}
            onChange={(e) => setNewItem({ ...newItem, name: e.target.value })}
            style={{ height: 40, padding: "0 10px", border: "1px solid #E7D9C0", borderRadius: 8 }}
          />
          <input
            placeholder="Price (Rs)"
            type="number"
            step="1"
            min="1"
            required
            value={newItem.price_rupees}
            onChange={(e) => setNewItem({ ...newItem, price_rupees: e.target.value })}
            style={{ width: 100, height: 40, padding: "0 10px", border: "1px solid #E7D9C0", borderRadius: 8 }}
          />
          <input
            placeholder="Short description"
            value={newItem.description}
            onChange={(e) => setNewItem({ ...newItem, description: e.target.value })}
            style={{ flex: 1, minWidth: 160, height: 40, padding: "0 10px", border: "1px solid #E7D9C0", borderRadius: 8 }}
          />
          <label style={{ fontSize: 13, display: "flex", alignItems: "center", gap: 4 }}>
            <input
              type="checkbox"
              checked={newItem.is_jain_friendly}
              onChange={(e) => setNewItem({ ...newItem, is_jain_friendly: e.target.checked })}
            />
            Jain
          </label>
          <button type="submit" className="btn accent">Add item</button>
        </form>
      </section>

      <section className="card" style={{ padding: 18 }}>
        <h2 style={{ fontFamily: "Georgia, Cambria, serif", fontSize: 18, margin: "0 0 10px" }}>
          Bulk Price Adjust
        </h2>
        <div style={{ display: "flex", gap: 10, flexWrap: "wrap", alignItems: "center" }}>
          <select
            value={bulkCatId || ""}
            onChange={(e) => setBulkCatId(e.target.value ? Number(e.target.value) : undefined)}
            style={{ height: 38, border: "1px solid #E7D9C0", borderRadius: 8, backgroundColor: "#FFF" }}
          >
            <option value="">All categories</option>
            {data.categories.map((c) => (
              <option key={c.id} value={c.id}>{c.name}</option>
            ))}
          </select>
          <input
            type="number"
            value={bulkPct}
            onChange={(e) => setBulkPct(e.target.value)}
            style={{ width: 90, height: 38, padding: "0 8px", border: "1px solid #E7D9C0", borderRadius: 8 }}
            aria-label="Percent change"
          />
          <span style={{ fontSize: 13, color: "#6B5B4A" }}>%</span>
          <button
            type="button"
            className="btn"
            style={{ height: 38 }}
            onClick={async () => {
              const res = await api.bulkAdjustPrices({ percent: Number(bulkPct), category_id: bulkCatId, preview: true });
              setBulkPreview(res.changes);
            }}
          >
            Preview
          </button>
          {bulkPreview && (
            <button
              type="button"
              className="btn accent"
              style={{ height: 38 }}
              onClick={async () => {
                if (!window.confirm(`Apply ${bulkPct}% price adjustment to ${bulkPreview.length} items?`)) return;
                await api.bulkAdjustPrices({ percent: Number(bulkPct), category_id: bulkCatId, preview: false });
                setBulkPreview(null);
                setMsg("Bulk price adjustment applied.");
                refresh();
              }}
            >
              Apply changes
            </button>
          )}
        </div>
        {bulkPreview && (
          <ScrollButtons
            direction="vertical"
            step={120}
            style={{ marginTop: 12 }}
            viewportStyle={{ maxHeight: 200, fontSize: 13 }}
          >
            <div>
              {bulkPreview.slice(0, 15).map((c) => (
                <div key={c.id} style={{ display: "flex", justifyContent: "space-between", padding: "3px 0" }}>
                  <span>{c.name}</span>
                  <span className="tabular-nums">{formatPrice(c.old_price_paise)} → {formatPrice(c.new_price_paise)}</span>
                </div>
              ))}
              {bulkPreview.length > 15 && <div style={{ color: "#6B5B4A" }}>…and {bulkPreview.length - 15} more</div>}
            </div>
          </ScrollButtons>
        )}
      </section>

      {editing && (
        <section className="card" style={{ padding: 18, borderColor: "#D9822B" }}>
          <h3 style={{ fontFamily: "Georgia, Cambria, serif", margin: "0 0 10px" }}>Edit: {editing.name}</h3>
          <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fit, minmax(200px, 1fr))", gap: 10 }}>
            <input
              value={editing.name}
              onChange={(e) => setEditing({ ...editing, name: e.target.value })}
              style={{ height: 38, padding: "0 8px", border: "1px solid #E7D9C0", borderRadius: 8 }}
            />
            <input
              type="number"
              value={editPriceRupees}
              onChange={(e) => setEditPriceRupees(e.target.value)}
              style={{ height: 38, padding: "0 8px", border: "1px solid #E7D9C0", borderRadius: 8 }}
              aria-label="Price in rupees"
            />
            <input
              value={editing.description}
              onChange={(e) => setEditing({ ...editing, description: e.target.value })}
              placeholder="Description"
              style={{ height: 38, padding: "0 8px", border: "1px solid #E7D9C0", borderRadius: 8 }}
            />
            <select
              value={editing.spice_level}
              onChange={(e) => setEditing({ ...editing, spice_level: Number(e.target.value) })}
              style={{ height: 38, border: "1px solid #E7D9C0", borderRadius: 8, backgroundColor: "#FFF" }}
            >
              <option value={0}>Spice 0 (None)</option>
              <option value={1}>Spice 1 (Mild)</option>
              <option value={2}>Spice 2 (Medium)</option>
              <option value={3}>Spice 3 (Hot)</option>
            </select>
          </div>
          <div style={{ display: "flex", gap: 12, marginTop: 10, flexWrap: "wrap", alignItems: "center" }}>
            <label style={{ fontSize: 13 }}>
              <input
                type="checkbox"
                checked={editing.is_jain_friendly}
                onChange={(e) => setEditing({ ...editing, is_jain_friendly: e.target.checked })}
              />{" "}
              Jain-friendly
            </label>
            <input
              type="file"
              accept="image/jpeg,image/png,image/webp"
              onChange={async (e) => {
                const f = e.target.files?.[0];
                if (!f) return;
                const updated = await api.uploadMenuItemImage(editing.id, f);
                setEditing(updated);
                setMsg("Photo uploaded and converted to WebP.");
                refresh();
              }}
            />
            {!editing.image_is_placeholder && (
              <button
                type="button"
                className="btn"
                style={{ height: 34, fontSize: 12 }}
                onClick={async () => {
                  const updated = await api.revertMenuItemImage(editing.id);
                  setEditing(updated);
                  setMsg("Reverted to placeholder.");
                  refresh();
                }}
              >
                Revert to placeholder
              </button>
            )}
          </div>
          <div style={{ display: "flex", gap: 10, marginTop: 12 }}>
            <button
              type="button"
              className="btn accent"
              onClick={async () => {
                const newPaise = Math.round(Number(editPriceRupees) * 100);
                if (
                  newPaise !== editing.price_paise &&
                  !window.confirm(`Confirm price change from ${formatPrice(editing.price_paise)} to ${formatPrice(newPaise)}?`)
                ) {
                  return;
                }
                await api.updateAdminMenuItem(editing.id, {
                  name: editing.name,
                  description: editing.description,
                  price_paise: newPaise,
                  spice_level: editing.spice_level,
                  is_jain_friendly: editing.is_jain_friendly,
                });
                setEditing(null);
                setMsg("Item updated.");
                refresh();
              }}
            >
              Save changes
            </button>
            <button type="button" className="btn" onClick={() => setEditing(null)}>Cancel</button>
          </div>
        </section>
      )}

      {data.categories.map((cat) => (
        <section key={cat.id} className="card" style={{ padding: 16 }}>
          <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: 10 }}>
            <h3 style={{ fontFamily: "Georgia, Cambria, serif", margin: 0 }}>
              {cat.name} {cat.is_archived ? "(Archived)" : ""}
            </h3>
            <button
              type="button"
              className="btn"
              style={{ height: 32, padding: "0 10px", fontSize: 12 }}
              onClick={async () => {
                await api.updateAdminCategory(cat.id, { is_archived: !cat.is_archived });
                refresh();
              }}
            >
              {cat.is_archived ? "Unarchive" : "Archive"}
            </button>
          </div>
          <div style={{ display: "flex", flexDirection: "column", gap: 6 }}>
            {cat.items.map((item) => (
              <div
                key={item.id}
                draggable
                onDragStart={() => setDragId(item.id)}
                onDragOver={(e) => e.preventDefault()}
                onDrop={() => handleReorder(cat, item.id)}
                style={{
                  display: "flex",
                  justifyContent: "space-between",
                  alignItems: "center",
                  gap: 10,
                  padding: "8px 10px",
                  border: "1px solid #E7D9C0",
                  borderRadius: 8,
                  opacity: item.is_archived ? 0.55 : 1,
                }}
              >
                <div>
                  <strong>{item.name}</strong>{" "}
                  <span className="tabular-nums">{formatPrice(item.price_paise)}</span>
                  <span style={{ fontSize: 12, color: "#6B5B4A", marginLeft: 8 }}>
                    {item.image_is_placeholder ? "Placeholder" : "Real photo"}
                  </span>
                </div>
                <div style={{ display: "flex", gap: 6, flexWrap: "wrap" }}>
                  <button
                    type="button"
                    className="btn"
                    style={{ height: 30, padding: "0 8px", fontSize: 12 }}
                    onClick={async () => {
                      await api.updateAdminMenuItem(item.id, { is_available: !item.is_available });
                      refresh();
                    }}
                  >
                    {item.is_available ? "Available" : "Sold out"}
                  </button>
                  <button
                    type="button"
                    className="btn"
                    style={{ height: 30, padding: "0 8px", fontSize: 12 }}
                    onClick={() => {
                      setEditing(item);
                      setEditPriceRupees(String(Math.round(item.price_paise / 100)));
                    }}
                  >
                    Edit
                  </button>
                  <button
                    type="button"
                    className="btn"
                    style={{ height: 30, padding: "0 8px", fontSize: 12 }}
                    onClick={async () => {
                      await api.updateAdminMenuItem(item.id, { is_archived: !item.is_archived });
                      refresh();
                    }}
                  >
                    {item.is_archived ? "Restore" : "Archive"}
                  </button>
                </div>
              </div>
            ))}
          </div>
        </section>
      ))}

      <section className="card" style={{ padding: 16 }}>
        <h3 style={{ fontFamily: "Georgia, Cambria, serif", margin: "0 0 10px" }}>
          Recent Price &amp; Availability Audit Log
        </h3>
        <table style={{ width: "100%", borderCollapse: "collapse", fontSize: 13 }}>
          <thead>
            <tr style={{ textAlign: "left", borderBottom: "1px solid #E7D9C0" }}>
              <th style={{ padding: 6 }}>Item</th>
              <th style={{ padding: 6 }}>Field</th>
              <th style={{ padding: 6 }}>Old</th>
              <th style={{ padding: 6 }}>New</th>
              <th style={{ padding: 6 }}>Who</th>
              <th style={{ padding: 6 }}>When</th>
            </tr>
          </thead>
          <tbody>
            {data.audit_logs.map((l) => (
              <tr key={l.id} style={{ borderBottom: "1px solid #F5EBD6" }}>
                <td style={{ padding: 6 }}>{l.item_name}</td>
                <td style={{ padding: 6 }}>{l.field_name}</td>
                <td style={{ padding: 6 }}>{l.old_value}</td>
                <td style={{ padding: 6 }}>{l.new_value}</td>
                <td style={{ padding: 6 }}>{l.actor}</td>
                <td style={{ padding: 6 }}>{new Date(l.created_at).toLocaleString("en-IN", { timeZone: "Asia/Kolkata" })}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </section>
    </div>
  );
}
