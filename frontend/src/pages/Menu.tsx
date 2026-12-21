import { useQuery } from "@tanstack/react-query";
import { api } from "../api";
import { Footer } from "../components/Footer";
import { Header } from "../components/Header";
import { MenuItemCard } from "../components/MenuItemCard";

type MenuItem = {
  id: number;
  slug: string;
  name: string;
  description: string;
  price_paise: number;
  is_available: boolean;
  spice_level: number;
  is_jain_friendly: boolean;
  image_is_placeholder: boolean;
  image_url: string | null;
};

type MenuCategory = {
  id: number;
  slug: string;
  name: string;
  sort_order: number;
  items: MenuItem[];
};

export function MenuPage() {
  const {
    data: categories,
    isLoading,
    error,
  } = useQuery<MenuCategory[], Error>({
    queryKey: ["menu"],
    queryFn: api.getMenu,
  });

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

  return (
    <div className="app-shell">
      <Header />
      <main className="main">
        <div className="container">
          <h1 className="section-title" style={{ marginBottom: 20 }}>
            Menu
          </h1>
          <div style={{ display: "grid", gap: 20 }}>
            {categories.map((category) => (
              <section key={category.slug}>
                <h2 style={{ fontFamily: "Georgia, Cambria, serif", fontSize: 22, margin: "0 0 14px 0", color: "#2A1F17" }}>
                  {category.name}
                </h2>
                <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fill, minmax(200px, 1fr))", gap: 16 }}>
                  {category.items.map((item) => (
                    <MenuItemCard key={item.id} item={item} />
                  ))}
                </div>
              </section>
            ))}
          </div>
        </div>
      </main>
      <Footer />
    </div>
  );
}
