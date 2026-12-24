import { useState } from "react";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import { api, formatPrice } from "../api";
import { OfferBanner, type BannerTheme } from "../components/OfferBanner";
import type { AdminBanner, AdminOffer } from "../types/staff";

function toLocalInput(d: Date): string {
  const pad = (n: number) => String(n).padStart(2, "0");
  return `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())}T${pad(d.getHours())}:${pad(d.getMinutes())}`;
}

export function AdminBannersPage() {
  const queryClient = useQueryClient();
  const { data: banners } = useQuery<AdminBanner[]>({ queryKey: ["admin-banners"], queryFn: api.getAdminBanners });
  const { data: offers } = useQuery<AdminOffer[]>({ queryKey: ["admin-offers"], queryFn: api.getAdminOffers });
  const { data: menuData } = useQuery({ queryKey: ["admin-menu"], queryFn: api.getAdminMenu });

  const now = new Date();
  const nextWeek = new Date(now.getTime() + 7 * 86400 * 1000);

  const [title, setTitle] = useState("Weekend Family Special");
  const [subtitle, setSubtitle] = useState("Enjoy 10% off on orders above Rs 500.");
  const [discountLabel, setDiscountLabel] = useState("10% OFF");
  const [themeVariant, setThemeVariant] = useState<BannerTheme>("ink");
  const [ctaType, setCtaType] = useState<"none" | "item" | "category">("none");
  const [ctaCategory, setCtaCategory] = useState<number | "">("");
  const [ctaItem, setCtaItem] = useState<number | "">("");
  const [offerId, setOfferId] = useState<number | "">("");
  const [startsAt, setStartsAt] = useState(toLocalInput(now));
  const [endsAt, setEndsAt] = useState(toLocalInput(nextWeek));
  const [priority, setPriority] = useState("10");
  const [isActive, setIsActive] = useState(true);

  const [offerName, setOfferName] = useState("");
  const [offerType, setOfferType] = useState<"percent" | "flat">("percent");
  const [offerValue, setOfferValue] = useState("10");
  const [offerMinRs, setOfferMinRs] = useState("500");
  const [msg, setMsg] = useState<string | null>(null);

  const allItems = menuData?.categories.flatMap((c) => c.items) || [];

  return (
    <div style={{ display: "flex", flexDirection: "column", gap: 20 }}>
      {msg && (
        <div role="status" className="card" style={{ padding: 12, borderColor: "#2F5233", color: "#2F5233", fontWeight: 600 }}>
          {msg}
        </div>
      )}

      <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fit, minmax(320px, 1fr))", gap: 20, alignItems: "start" }}>
        <form
          className="card"
          style={{ padding: 20, display: "flex", flexDirection: "column", gap: 10 }}
          onSubmit={async (e) => {
            e.preventDefault();
            await api.createAdminBanner({
              title,
              subtitle,
              discount_label: discountLabel,
              theme_variant: themeVariant,
              cta_type: ctaType,
              cta_category: ctaType === "category" && ctaCategory ? Number(ctaCategory) : null,
              cta_item: ctaType === "item" && ctaItem ? Number(ctaItem) : null,
              offer: offerId ? Number(offerId) : null,
              starts_at: new Date(startsAt).toISOString(),
              ends_at: new Date(endsAt).toISOString(),
              priority: Number(priority) || 0,
              is_active: isActive,
            });
            setMsg("Banner created.");
            queryClient.invalidateQueries({ queryKey: ["admin-banners"] });
            queryClient.invalidateQueries({ queryKey: ["live-banners"] });
          }}
        >
          <h1 className="section-title" style={{ marginBottom: 4 }}>Banners &amp; Offers Studio</h1>
          <input value={title} onChange={(e) => setTitle(e.target.value)} placeholder="Banner title" required style={{ height: 38, padding: "0 10px", border: "1px solid #E7D9C0", borderRadius: 8 }} />
          <input value={subtitle} onChange={(e) => setSubtitle(e.target.value)} placeholder="Subtitle" style={{ height: 38, padding: "0 10px", border: "1px solid #E7D9C0", borderRadius: 8 }} />
          <input value={discountLabel} onChange={(e) => setDiscountLabel(e.target.value)} placeholder="Discount badge (e.g. 10% OFF)" style={{ height: 38, padding: "0 10px", border: "1px solid #E7D9C0", borderRadius: 8 }} />
          <div style={{ display: "flex", gap: 8, flexWrap: "wrap" }}>
            <select value={themeVariant} onChange={(e) => setThemeVariant(e.target.value as BannerTheme)} style={{ height: 38, border: "1px solid #E7D9C0", borderRadius: 8, backgroundColor: "#FFF" }}>
              <option value="ink">Ink (Dark)</option>
              <option value="leaf">Leaf Green</option>
              <option value="turmeric">Turmeric</option>
              <option value="clay">Clay</option>
            </select>
            <select value={ctaType} onChange={(e) => setCtaType(e.target.value as "none" | "item" | "category")} style={{ height: 38, border: "1px solid #E7D9C0", borderRadius: 8, backgroundColor: "#FFF" }}>
              <option value="none">No CTA</option>
              <option value="category">Link to Category</option>
              <option value="item">Link to Item</option>
            </select>
            {ctaType === "category" && (
              <select value={ctaCategory} onChange={(e) => setCtaCategory(e.target.value ? Number(e.target.value) : "")} style={{ height: 38, border: "1px solid #E7D9C0", borderRadius: 8, backgroundColor: "#FFF" }}>
                <option value="">Select category</option>
                {menuData?.categories.map((c) => <option key={c.id} value={c.id}>{c.name}</option>)}
              </select>
            )}
            {ctaType === "item" && (
              <select value={ctaItem} onChange={(e) => setCtaItem(e.target.value ? Number(e.target.value) : "")} style={{ height: 38, border: "1px solid #E7D9C0", borderRadius: 8, backgroundColor: "#FFF" }}>
                <option value="">Select item</option>
                {allItems.map((i) => <option key={i.id} value={i.id}>{i.name}</option>)}
              </select>
            )}
          </div>
          <select value={offerId} onChange={(e) => setOfferId(e.target.value ? Number(e.target.value) : "")} style={{ height: 38, border: "1px solid #E7D9C0", borderRadius: 8, backgroundColor: "#FFF" }}>
            <option value="">Optional linked offer rule</option>
            {offers?.map((o) => <option key={o.id} value={o.id}>{o.name}</option>)}
          </select>
          <div style={{ display: "flex", gap: 8, flexWrap: "wrap" }}>
            <input type="datetime-local" value={startsAt} onChange={(e) => setStartsAt(e.target.value)} style={{ height: 38, border: "1px solid #E7D9C0", borderRadius: 8 }} aria-label="Start date time" />
            <input type="datetime-local" value={endsAt} onChange={(e) => setEndsAt(e.target.value)} style={{ height: 38, border: "1px solid #E7D9C0", borderRadius: 8 }} aria-label="End date time" />
            <input type="number" value={priority} onChange={(e) => setPriority(e.target.value)} placeholder="Priority" style={{ width: 80, height: 38, padding: "0 8px", border: "1px solid #E7D9C0", borderRadius: 8 }} aria-label="Priority" />
          </div>
          <label style={{ fontSize: 13 }}>
            <input type="checkbox" checked={isActive} onChange={(e) => setIsActive(e.target.checked)} /> Active (uncheck to save as draft)
          </label>
          <button type="submit" className="btn accent">Create banner</button>
        </form>

        <div className="card" style={{ padding: 20 }}>
          <h2 style={{ fontFamily: "Georgia, Cambria, serif", fontSize: 18, margin: "0 0 12px" }}>
            Live Phone Preview (360px)
          </h2>
          <div style={{ width: 360, maxWidth: "100%", margin: "0 auto", padding: 14, backgroundColor: "#FAF3E8", borderRadius: 16, border: "1px solid #E7D9C0" }}>
            <OfferBanner
              title={title}
              subtitle={subtitle}
              discountLabel={discountLabel}
              themeVariant={themeVariant}
              ctaLabel={ctaType === "category" ? "Browse category" : ctaType === "item" ? "View dish" : undefined}
              onCta={ctaType !== "none" ? () => undefined : undefined}
            />
          </div>
        </div>
      </div>

      <section className="card" style={{ padding: 18 }}>
        <h2 style={{ fontFamily: "Georgia, Cambria, serif", fontSize: 18, margin: "0 0 10px" }}>All Banners</h2>
        {banners?.map((b) => (
          <div key={b.id} style={{ display: "flex", justifyContent: "space-between", alignItems: "center", padding: "8px 0", borderBottom: "1px solid #F5EBD6", gap: 10 }}>
            <div>
              <strong>{b.title}</strong>{" "}
              <span style={{ fontSize: 12, padding: "2px 6px", borderRadius: 6, backgroundColor: "#F5EBD6" }}>
                {b.state}
              </span>
              <span style={{ fontSize: 12, color: "#6B5B4A", marginLeft: 8 }}>Priority {b.priority}</span>
            </div>
            <div style={{ display: "flex", gap: 8 }}>
              <button
                type="button"
                className="btn"
                style={{ height: 32, padding: "0 10px", fontSize: 12 }}
                onClick={async () => {
                  await api.updateAdminBanner(b.id, { is_active: !b.is_active });
                  queryClient.invalidateQueries({ queryKey: ["admin-banners"] });
                  queryClient.invalidateQueries({ queryKey: ["live-banners"] });
                }}
              >
                {b.is_active ? "Set draft" : "Activate"}
              </button>
              <button
                type="button"
                className="btn"
                style={{ height: 32, padding: "0 10px", fontSize: 12, color: "#B5542F" }}
                onClick={async () => {
                  await api.deleteAdminBanner(b.id);
                  queryClient.invalidateQueries({ queryKey: ["admin-banners"] });
                  queryClient.invalidateQueries({ queryKey: ["live-banners"] });
                }}
              >
                Delete
              </button>
            </div>
          </div>
        ))}
      </section>

      <section className="card" style={{ padding: 18 }}>
        <h2 style={{ fontFamily: "Georgia, Cambria, serif", fontSize: 18, margin: "0 0 10px" }}>
          Server-Side Offer Rules
        </h2>
        <form
          onSubmit={async (e) => {
            e.preventDefault();
            if (!offerName.trim()) return;
            const val = offerType === "flat" ? Math.round(Number(offerValue) * 100) : Math.round(Number(offerValue));
            await api.createAdminOffer({
              name: offerName.trim(),
              discount_type: offerType,
              discount_value: val,
              min_order_paise: Math.round(Number(offerMinRs || 0) * 100),
              valid_from: new Date(startsAt).toISOString(),
              valid_until: new Date(endsAt).toISOString(),
              is_active: true,
            });
            setOfferName("");
            setMsg("Offer rule created.");
            queryClient.invalidateQueries({ queryKey: ["admin-offers"] });
          }}
          style={{ display: "flex", gap: 8, flexWrap: "wrap", alignItems: "center", marginBottom: 12 }}
        >
          <input value={offerName} onChange={(e) => setOfferName(e.target.value)} placeholder="Offer name" required style={{ height: 38, padding: "0 10px", border: "1px solid #E7D9C0", borderRadius: 8 }} />
          <select value={offerType} onChange={(e) => setOfferType(e.target.value as "percent" | "flat")} style={{ height: 38, border: "1px solid #E7D9C0", borderRadius: 8, backgroundColor: "#FFF" }}>
            <option value="percent">Percent (%)</option>
            <option value="flat">Flat (Rs)</option>
          </select>
          <input type="number" value={offerValue} onChange={(e) => setOfferValue(e.target.value)} placeholder="Value" style={{ width: 90, height: 38, padding: "0 8px", border: "1px solid #E7D9C0", borderRadius: 8 }} />
          <input type="number" value={offerMinRs} onChange={(e) => setOfferMinRs(e.target.value)} placeholder="Min order (Rs)" style={{ width: 120, height: 38, padding: "0 8px", border: "1px solid #E7D9C0", borderRadius: 8 }} />
          <button type="submit" className="btn accent">Add offer</button>
        </form>
        {offers?.map((o) => (
          <div key={o.id} style={{ display: "flex", justifyContent: "space-between", alignItems: "center", padding: "6px 0", borderBottom: "1px solid #F5EBD6" }}>
            <span>
              <strong>{o.name}</strong> —{" "}
              {o.discount_type === "percent" ? `${o.discount_value}% off` : `${formatPrice(o.discount_value)} off`}{" "}
              (min {formatPrice(o.min_order_paise)})
            </span>
            <button
              type="button"
              className="btn"
              style={{ height: 30, padding: "0 8px", fontSize: 12 }}
              onClick={async () => {
                await api.updateAdminOffer(o.id, { is_active: !o.is_active });
                queryClient.invalidateQueries({ queryKey: ["admin-offers"] });
              }}
            >
              {o.is_active ? "Active" : "Disabled"}
            </button>
          </div>
        ))}
      </section>
    </div>
  );
}
