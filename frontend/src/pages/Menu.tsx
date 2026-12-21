import { useState } from "react";
import { useQuery } from "@tanstack/react-query";
import type { MenuCategory, MenuItem } from "../types/menu";
import { api } from "../api";
import { Footer } from "../components/Footer";
import { Header } from "../components/Header";
import { MenuItemCard } from "../components/MenuItemCard";
import { CategoryTabs } from "../components/CategoryTabs";
import { MenuSearch } from "../components/MenuSearch";
import { ItemSheet } from "../components/ItemSheet";
import { CartDrawer } from "../components/CartDrawer";
import { CartBar } from "../components/CartBar";
import { useCartStore } from "../store/cart";

export function MenuPage() {
  const {
    data: categories,
    isLoading,
    error,
  } = useQuery<MenuCategory[], Error>({
    queryKey: ["menu"],
    queryFn: api.getMenu,
  });

  const [search, setSearch] = useState("");
  const [activeCategory, setActiveCategory] = useState<string | null>(null);
  const [showJain, setShowJain] = useState(false);
  const [spiceMax, setSpiceMax] = useState<number | null>(null);
  const [openItem, setOpenItem] = useState<MenuItem | null>(null);
  const [cartOpen, setCartOpen] = useState(false);

  const lines = useCartStore((state) => state.lines);

  if (isLoading) {
    return (
      <div className="app-shell">
        <Header />
        <main className="main">
          <div className="container">
            <div className="state">
              <div className="state-title">Loading menu</div>
            </div>
          </div>
        </main>
        <Footer />
      </div>
    );
  }

  if (error) {
    return (
      <div className="app-shell">
        <Header />
        <main className="main">
          <div className="container">
            <div className="state">
              <div className="state-title">Unable to load menu</div>
              <p style={{ margin: 0, color: "#6B5B4A" }}>Please try again later.</p>
            </div>
          </div>
        </main>
        <Footer />
      </div>
    );
  }

  if (!categories || categories.length === 0) {
    return (
      <div className="app-shell">
        <Header />
        <main className="main">
          <div className="container">
            <div className="state">
              <div className="state-title">No items available</div>
              <p style={{ margin: 0, color: "#6B5B4A" }}>Please check back later.</p>
            </div>
          </div>
        </main>
        <Footer />
      </div>
    );
  }

  const allItems: MenuItem[] = categories.flatMap((c: MenuCategory) => c.items);
  const itemsById: Record<number, MenuItem> = {};
  allItems.forEach((item) => {
    itemsById[item.id] = item;
  });

  const filtered = allItems.filter((item) => {
    const matchSearch = item.name
      .toLowerCase()
      .includes(search.toLowerCase());
    const matchJain = !showJain || item.is_jain_friendly;
    const matchSpice =
      spiceMax == null || item.spice_level <= spiceMax;
    return matchSearch && matchJain && matchSpice;
  });

  const subtotal = lines.reduce(
    (sum, line) => sum + (itemsById[line.menuItemId]?.price_paise || 0) * line.quantity,
    0
  );

  return (
    <div className="app-shell">
      <Header />
      <main className="main">
        <div className="container">
          <h1 className="section-title" style={{ marginBottom: 12 }}>
            Menu
          </h1>
          <MenuSearch value={search} onChange={setSearch} />
          <div style={{ display: "flex", gap: 10, marginBottom: 18, flexWrap: "wrap" }}>
            <button
              type="button"
              className={`filter-chip ${showJain ? "active" : ""}`}
              onClick={() => setShowJain(!showJain)}
              aria-pressed={showJain}
            >
              Jain-friendly
            </button>
            <button
              type="button"
              className={`filter-chip ${spiceMax != null ? "active" : ""}`}
              onClick={() => setSpiceMax(spiceMax == null ? 0 : null)}
              aria-pressed={spiceMax != null}
            >
              Mild only (≤1)
            </button>
          </div>
          <CategoryTabs
            categories={categories}
            activeSlug={activeCategory}
            onSelect={setActiveCategory}
          />
          <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fill, minmax(200px, 1fr))", gap: 16 }}>
            {filtered
              .filter(
                (item) =>
                  activeCategory == null ||
                  categories.some(
                    (c: MenuCategory) =>
                      c.slug === activeCategory &&
                      c.items.some((i: MenuItem) => i.id === item.id)
                  )
              )
              .map((item) => (
                <MenuItemCard
                  key={item.id}
                  item={item}
                  onTap={() => setOpenItem(item)}
                />
              ))}
            {filtered.length === 0 && (
              <div className="state" style={{ gridColumn: "1 / -1" }}>
                <div className="state-title">No matching items</div>
              </div>
            )}
          </div>
        </div>
      </main>
      <Footer />
      <CartBar totalPaise={subtotal} onOpen={() => setCartOpen(true)} />
      <CartDrawer open={cartOpen} itemsById={itemsById} onClose={() => setCartOpen(false)} />
      {openItem && (
        <ItemSheet item={openItem} onClose={() => setOpenItem(null)} />
      )}
    </div>
  );
}
