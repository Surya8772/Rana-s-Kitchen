import { QueryClient } from "@tanstack/react-query";

export const API_BASE = "/api";

export const queryClient = new QueryClient({
  defaultOptions: {
    queries: {
      staleTime: 5 * 60 * 1000,
      retry: 1,
    },
  },
});

async function request(path: string, init?: RequestInit) {
  const res = await fetch(`${API_BASE}${path}`, {
    headers: { "Accept": "application/json", ...(init?.headers || {}) },
    ...init,
  });
  if (!res.ok) {
    throw new Error(`API ${path} failed: ${res.status}`);
  }
  if (res.status === 204) {
    return null;
  }
  return res.json();
}

export const api = {
  getRestaurant: () => request("/v1/restaurant/"),
  getMenu: () => request("/v1/menu/"),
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
