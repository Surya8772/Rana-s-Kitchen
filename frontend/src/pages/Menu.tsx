import { useState } from "react";
import { createPortal } from "react-dom";
import { AnimatePresence, motion } from "framer-motion";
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
import { Hero3D } from "../components/Hero3D";
import { PopularDishes } from "../components/PopularDishes";
import { OfferBanner } from "../components/OfferBanner";
import { MenuItemSkeleton } from "../components/SkeletonBlock";
import { ToggleSquash } from "../components/ToggleSquash";
import { ScrollButtons } from "../components/ScrollButtons";
import { useQuery } from "@tanstack/react-query";
import { useT } from "../lib/i18n";
import { useCartStore } from "../store/cart";

const sheetVariants = {
  hidden: { opacity: 0, y: 40 },
  visible: { opacity: 1, y: 0, transition: { duration: 0.2 } },
  exit: { opacity: 0, y: 40, transition: { duration: 0.15 } },
};

const pageVariants = {
  hidden: { opacity: 0 },
  visible: { opacity: 1, transition: { duration: 0.2 } },
};

export function MenuPage() {
  const t = useT();
  const {
    data: categories,
    isLoading,
    error,
  } = useQuery<MenuCategory[], Error>({
    queryKey: ["menu"],
    queryFn: api.getMenu,
    refetchInterval: 15000,
  });

  const { data: liveBanners } = useQuery({
    queryKey: ["live-banners"],
    queryFn: api.getLiveBanners,
    refetchInterval: 30000,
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
            {/* Skeleton Handoff */}
            <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fill, minmax(200px, 1fr))", gap: 16, paddingTop: 24 }}>
              {Array.from({ length: 8 }).map((_, i) => (
                <MenuItemSkeleton key={i} />
              ))}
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

  const featured = allItems.find((i) => i.name === "Paneer Butter Masala") || allItems[0];

  const filtered = allItems.filter((item) => {
    const matchSearch = item.name.toLowerCase().includes(search.toLowerCase());
    const matchJain = !showJain || item.is_jain_friendly;
    const matchSpice = spiceMax == null || item.spice_level <= spiceMax;
    return matchSearch && matchJain && matchSpice;
  });

  const visibleItems = filtered.filter(
    (item) =>
      activeCategory == null ||
      categories.some(
        (c: MenuCategory) =>
          c.slug === activeCategory &&
          c.items.some((i: MenuItem) => i.id === item.id)
      )
  );

  const subtotal = lines.reduce(
    (sum, line) => sum + (itemsById[line.menuItemId]?.price_paise || 0) * line.quantity,
    0
  );

  return (
    <div className="app-shell" style={{ animationPlayState: "running" }}>
      <motion.div
        initial="hidden"
        animate="visible"
        variants={pageVariants}
      >
        <Header />
        <main className="main">
          <div className="container">
            <Hero3D featured={featured} onSelect={setOpenItem} />
            {liveBanners && liveBanners.length > 0 && (
              <OfferBanner
                title={liveBanners[0].title}
                subtitle={liveBanners[0].subtitle}
                discountLabel={liveBanners[0].discount_label}
                themeVariant={liveBanners[0].theme_variant}
                imageUrl={liveBanners[0].image_url}
                ctaLabel={
                  liveBanners[0].cta_type === "category"
                    ? "Browse category"
                    : liveBanners[0].cta_type === "item"
                    ? "View dish"
                    : undefined
                }
                onCta={
                  liveBanners[0].cta_type === "category" && liveBanners[0].cta_category_slug
                    ? () => setActiveCategory(liveBanners[0].cta_category_slug)
                    : liveBanners[0].cta_type === "item" && liveBanners[0].cta_item_slug
                    ? () => {
                        const target = allItems.find((i) => i.slug === liveBanners[0].cta_item_slug);
                        if (target) setOpenItem(target);
                      }
                    : undefined
                }
              />
            )}
            <PopularDishes items={allItems} onItemTap={setOpenItem} />
            <h1 className="section-title" style={{ marginBottom: 12 }}>
              {t("menu")}
            </h1>
            <MenuSearch value={search} onChange={setSearch} />
            {/* Toggle Squash – Jain and Mild filters use spring toggle */}
            <div style={{ display: "flex", gap: 16, marginBottom: 18, flexWrap: "wrap", alignItems: "center" }}>
              <ToggleSquash
                checked={showJain}
                onChange={setShowJain}
                label={t("jainFriendly")}
                id="jain-toggle"
              />
              <ToggleSquash
                checked={spiceMax != null}
                onChange={(v) => setSpiceMax(v ? 1 : null)}
                label={t("mildOnly")}
                id="mild-toggle"
              />
            </div>
            <CategoryTabs
              categories={categories}
              activeSlug={activeCategory}
              onSelect={setActiveCategory}
            />
            <div
              style={{
                display: "grid",
                gridTemplateColumns: "repeat(auto-fill, minmax(220px, 1fr))",
                gap: 16,
                alignItems: "stretch",
              }}
            >
              {visibleItems.map((item) => (
                <MenuItemCard
                  key={item.id}
                  item={item}
                  onTap={() => setOpenItem(item)}
                />
              ))}
              {visibleItems.length === 0 && (
                <div className="state" style={{ gridColumn: "1 / -1" }}>
                  <div className="state-title">{t("noMatching")}</div>
                </div>
              )}
            </div>
          </div>
        </main>
        <Footer />
        <CartBar totalPaise={subtotal} onOpen={() => setCartOpen(true)} />
        {typeof document !== "undefined" &&
          createPortal(
            <CartDrawer
              open={cartOpen}
              itemsById={itemsById}
              onClose={() => setCartOpen(false)}
            />,
            document.body
          )}
        {typeof document !== "undefined" &&
          createPortal(
            <AnimatePresence>
              {openItem && (
                <motion.div
                  initial="hidden"
                  animate="visible"
                  exit="exit"
                  variants={sheetVariants}
                  onClick={(e) => {
                    if (e.target === e.currentTarget) setOpenItem(null);
                  }}
                  style={{
                    position: "fixed",
                    inset: 0,
                    zIndex: 70,
                    backgroundColor: "rgba(42, 31, 23, 0.45)",
                    display: "flex",
                    alignItems: "flex-end",
                    justifyContent: "center",
                    paddingBottom: 0,
                  }}
                >
                  <motion.div
                    initial={{ opacity: 0, y: 40 }}
                    animate={{ opacity: 1, y: 0 }}
                    exit={{ opacity: 0, y: 40 }}
                    transition={{ duration: 0.2 }}
                    style={{
                      backgroundColor: "#FFFFFF",
                      borderRadius: "16px 16px 0 0",
                      width: "100%",
                      maxWidth: 520,
                      boxShadow: "0 -4px 24px rgba(42, 31, 23, 0.16)",
                    }}
                  >
                    <ScrollButtons direction="vertical" step={220} viewportStyle={{ maxHeight: "82vh" }}>
                      <ItemSheet
                        item={openItem}
                        embedded
                        onClose={() => setOpenItem(null)}
                        onViewCart={() => setCartOpen(true)}
                      />
                    </ScrollButtons>
                  </motion.div>
                </motion.div>
              )}
            </AnimatePresence>,
            document.body
          )}
      </motion.div>
    </div>
  );
}
