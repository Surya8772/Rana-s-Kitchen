import type { MenuItem } from "../types/menu";
import { useT } from "../lib/i18n";
import { CardTilt } from "./CardTilt";
import { FoodImage } from "./FoodImage";
import { formatPrice } from "../api";
import { ScrollButtons } from "./ScrollButtons";

type PopularDishesProps = {
  items: MenuItem[];
  onItemTap: (item: MenuItem) => void;
};

export function PopularDishes({ items, onItemTap }: PopularDishesProps) {
  const t = useT();
  const featured = items.filter((item) => item.is_available).slice(0, 4);

  return (
    <section className="popular-dishes">
      <h2
        className="section-title"
        style={{ fontFamily: "Georgia, Cambria, serif", fontSize: 24, margin: "0 0 16px 0" }}
      >
        {t("popularDishes")}
      </h2>
      <ScrollButtons direction="horizontal" step={240}>
        <div style={{ display: "flex", gap: 12, paddingBottom: 12 }}>
        {featured.map((item) => (
          <CardTilt key={item.id}>
            <article
              onClick={() => onItemTap(item)}
              onKeyDown={(e) => {
                if (e.key === "Enter" || e.key === " ") {
                  e.preventDefault();
                  onItemTap(item);
                }
              }}
              role="button"
              tabIndex={0}
              aria-label={item.is_available ? item.name : `${item.name}, sold out`}
              style={{
                cursor: item.is_available ? "pointer" : "default",
                flex: "0 0 auto",
                width: 170,
                display: "flex",
                flexDirection: "column",
                gap: 8,
              }}
            >
              <FoodImage item={item} width={170} height={170} />
              <h3
                style={{
                  fontFamily: "Georgia, Cambria, serif",
                  fontSize: 16,
                  margin: 0,
                  color: "#2A1F17",
                }}
              >
                {item.name}
              </h3>
              <span className="tabular-nums" style={{ fontSize: 16, fontWeight: 600, color: "#2A1F17" }}>
                {formatPrice(item.price_paise)}
              </span>
            </article>
          </CardTilt>
        ))}
        </div>
      </ScrollButtons>
    </section>
  );
}
