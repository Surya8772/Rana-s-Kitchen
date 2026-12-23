import { describe, expect, it } from "vitest";
import { renderToStaticMarkup } from "react-dom/server";
import { MemoryRouter } from "react-router-dom";
import { ItemSheet } from "./ItemSheet";
import { CartDrawer } from "./CartDrawer";
import { useCartStore } from "../store/cart";
import type { MenuItem } from "../types/menu";

const item: MenuItem = {
  id: 1,
  slug: "paneer-tikka",
  name: "Paneer Tikka",
  description: "Charred cottage cheese",
  price_paise: 24000,
  is_available: true,
  spice_level: 1,
  is_jain_friendly: false,
  image_is_placeholder: true,
  image_url: null,
};

describe("sheet visibility", () => {
  it("ItemSheet is visible and offers Add before the item is in the cart", () => {
    useCartStore.setState({ lines: [] });
    const html = renderToStaticMarkup(<ItemSheet item={item} onClose={() => undefined} />);
    expect(html).toContain('aria-hidden="false"');
    expect(html).toContain(">Add<");
  });

  it("CartDrawer is visible when open", () => {
    useCartStore.setState({ lines: [] });
    const html = renderToStaticMarkup(
      <MemoryRouter>
        <CartDrawer open itemsById={{}} onClose={() => undefined} />
      </MemoryRouter>
    );
    expect(html).toContain('aria-hidden="false"');
    expect(html).toContain("Your cart");
  });
});
