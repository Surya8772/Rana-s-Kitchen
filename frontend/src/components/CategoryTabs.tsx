import type { MenuCategory } from "../types/menu";

type CategoryTabsProps = {
  categories: MenuCategory[];
  activeSlug: string | null;
  onSelect: (slug: string) => void;
};

export function CategoryTabs({
  categories,
  activeSlug,
  onSelect,
}: CategoryTabsProps) {
  return (
    <nav className="category-tabs" aria-label="Menu categories">
      <div className="category-tabs-scroll">
        {categories.map((category) => (
          <button
            key={category.slug}
            type="button"
            role="tab"
            aria-selected={activeSlug === category.slug}
            aria-controls={`category-${category.slug}`}
            className={`category-tab ${activeSlug === category.slug ? "active" : ""}`}
            onClick={() => onSelect(category.slug)}
          >
            {category.name}
          </button>
        ))}
      </div>
    </nav>
  );
}
