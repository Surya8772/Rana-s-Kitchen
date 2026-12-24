import { describe, it, expect, beforeEach } from "vitest";
import { useCartStore } from "./cart";

beforeEach(() => {
  useCartStore.setState({ lines: [] });
});

describe("cart store", () => {
  it("adds items and increments quantity", () => {
    useCartStore.getState().addItem(1);
    useCartStore.getState().addItem(1);
    useCartStore.getState().addItem(2);
    const { lines, totalQuantity, lineQuantity } = useCartStore.getState();
    expect(totalQuantity()).toBe(3);
    expect(lineQuantity(1)).toBe(2);
    expect(lineQuantity(2)).toBe(1);
    expect(lines).toHaveLength(2);
  });

  it("setQuantity updates and removes at zero", () => {
    useCartStore.getState().addItem(1);
    useCartStore.getState().setQuantity(1, 5);
    expect(useCartStore.getState().lineQuantity(1)).toBe(5);
    useCartStore.getState().setQuantity(1, 0);
    expect(useCartStore.getState().lineQuantity(1)).toBe(0);
    expect(useCartStore.getState().lines).toHaveLength(0);
  });

  it("removeItem removes a line", () => {
    useCartStore.getState().addItem(1);
    useCartStore.getState().addItem(2);
    useCartStore.getState().removeItem(1);
    expect(useCartStore.getState().lines).toHaveLength(1);
    expect(useCartStore.getState().lineQuantity(2)).toBe(1);
  });

  it("clear empties the cart", () => {
    useCartStore.getState().addItem(1);
    useCartStore.getState().addItem(2);
    useCartStore.getState().clear();
    expect(useCartStore.getState().lines).toHaveLength(0);
    expect(useCartStore.getState().totalQuantity()).toBe(0);
  });

  it("persists lines array rather than boolean", () => {
    useCartStore.getState().addItem(7);
    const raw = sessionStorage.getItem("ranas_cart");
    expect(raw).toBeTruthy();
    const parsed = JSON.parse(raw as string);
    expect(Array.isArray(parsed.state.lines)).toBe(true);
    expect(parsed.state.lines).toEqual([{ menuItemId: 7, quantity: 1 }]);
  });
});
