import { QueryClient } from "@tanstack/react-query";
import type { MenuCategory } from "./types/menu";
import type { Order } from "./types/order";
import type { Restaurant } from "./types/restaurant";

export const API_BASE = "/api";

export const queryClient = new QueryClient({
  defaultOptions: {
    queries: {
      staleTime: 5 * 60 * 1000,
      retry: 1,
    },
  },
});

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const res = await fetch(`${API_BASE}${path}`, {
    headers: { "Accept": "application/json", ...(init?.headers || {}) },
    ...init,
  });
  if (!res.ok) {
    let message = `Request failed (${res.status}). Please try again.`;
    try {
      const body = await res.json();
      if (typeof body?.error === "string") message = body.error;
    } catch {
      // keep the generic message when the body is not JSON
    }
    throw new Error(message);
  }
  if (res.status === 204) {
    return null as T;
  }
  return (await res.json()) as T;
}

export const api = {
  getRestaurant: () => request<Restaurant>("/v1/restaurant/"),
  getMenu: () => request<MenuCategory[]>("/v1/menu/"),
  getOrders: () => request<Order[]>("/v1/orders/"),
  placeOrder: (lines: { menuItemId: number; quantity: number }[], idempotencyKey: string) =>
    request<Order>("/v1/orders/", {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
        "Idempotency-Key": idempotencyKey,
      },
      body: JSON.stringify({
        items: lines.map((line) => ({
          menu_item_id: line.menuItemId,
          quantity: line.quantity,
        })),
      }),
    }),
};

export function formatPrice(paise: number | null | undefined): string {
  if (paise == null) return "\u20B90";
  const rupees = Math.round(paise / 100);
  const sign = rupees < 0 ? "-" : "";
  const abs = Math.abs(rupees);
  const formatted = toIndianGrouping(abs);
  return `${sign}\u20B9${formatted}`;
}

function toIndianGrouping(n: number): string {
  const s = String(n);
  if (s.length <= 3) return s;
  const lastThree = s.slice(-3);
  const rest = s.slice(0, -3);
  const groups = rest.replace(/(\d)(?=(\d{2})+(?!\d))/g, "$1,");
  return groups ? `${groups},${lastThree}` : lastThree;
}
