import { motion } from "framer-motion";
import type { MenuCategory } from "../types/menu";
import { ScrollButtons } from "./ScrollButtons";

type CategoryTabsProps = {
  categories: MenuCategory[];
  activeSlug: string | null;
  onSelect: (slug: string) => void;
};

/**
 * CategoryTabs (Tag Pill Glide) – the active-tab background pill is a
 * shared-layout `motion.div` with `layoutId="category-pill"` that glides
 * smoothly between tabs via Framer Motion's layout animation.
 */
export function CategoryTabs({
  categories,
  activeSlug,
  onSelect,
}: CategoryTabsProps) {
  return (
    <nav className="category-tabs" aria-label="Menu categories">
      <ScrollButtons direction="horizontal" step={220}>
        <div className="category-tabs-scroll">
          {categories.map((category) => {
            const isActive = activeSlug === category.slug;
            return (
              <button
                key={category.slug}
                type="button"
                role="tab"
                aria-selected={isActive}
                aria-controls={`category-${category.slug}`}
                className="category-tab"
                onClick={() => onSelect(category.slug)}
                style={{
                  position: "relative",
                  color: isActive ? "#FFFFFF" : "var(--ink)",
                  border: isActive ? "1px solid var(--turmeric)" : "1px solid var(--border)",
                  background: "transparent",
                  zIndex: 1,
                }}
              >
                {isActive && (
                  <motion.span
                    layoutId="category-pill"
                    transition={{ type: "spring", stiffness: 420, damping: 32 }}
                    style={{
                      position: "absolute",
                      inset: -1,
                      borderRadius: 20,
                      backgroundColor: "var(--turmeric)",
                      zIndex: -1,
                    }}
                  />
                )}
                {category.name}
              </button>
            );
          })}
        </div>
      </ScrollButtons>
    </nav>
  );
}
