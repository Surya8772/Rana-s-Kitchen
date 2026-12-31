import { QueryClient } from "@tanstack/react-query";
import type { Bill, CurrentBillResponse, BillRequest } from "./types/billing";
import type { MenuCategory } from "./types/menu";
import type { Order } from "./types/order";
import type { Restaurant } from "./types/restaurant";
import type { Review, ReviewsResponse } from "./types/review";
import type {
  AdminBanner,
  AdminMenuCategory,
  AdminMenuItem,
  AdminOffer,
  AdminSettings,
  AdminTableQr,
  AnalyticsPeriod,
  DashboardAnalytics,
  HistoryKind,
  MenuAuditEntry,
  PaginatedResponse,
  StaffRole,
  StaffUser,
} from "./types/staff";

export const API_BASE = (import.meta.env.VITE_API_URL as string | undefined) || "/api";
export const BACKEND_ORIGIN = API_BASE.replace(/\/api\/?$/, "");

export function resolveBackendUrl(url: string | null | undefined): string {
  if (!url) return "";
  if (/^https?:\/\//i.test(url)) return url;
  return `${BACKEND_ORIGIN}${url.startsWith("/") ? "" : "/"}${url}`;
}

let csrfToken = "";
let csrfPromise: Promise<string> | null = null;

function getCookie(name: string): string {
  const m = document.cookie.match(new RegExp(`(?:^|; )${name}=([^;]*)`));
  return m ? decodeURIComponent(m[1]) : "";
}

function getCsrfToken(): string {
  return getCookie("csrftoken") || csrfToken;
}

async function ensureCsrfToken(): Promise<string> {
  const existing = getCsrfToken();
  if (existing) return existing;
  if (!csrfPromise) {
    csrfPromise = fetch(`${API_BASE}/v1/staff/login/`, {
      credentials: "include",
      headers: { Accept: "application/json" },
    })
      .then(async (res) => {
        if (!res.ok) return "";
        const body = await res.json().catch(() => null);
        if (body && typeof body.csrf_token === "string") {
          csrfToken = body.csrf_token;
        }
        return getCsrfToken();
      })
      .catch(() => "")
      .finally(() => {
        csrfPromise = null;
      });
  }
  return csrfPromise;
}

export const queryClient = new QueryClient({
  defaultOptions: {
    queries: {
      staleTime: 5 * 60 * 1000,
      retry: 1,
    },
  },
});

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const method = (init?.method || "GET").toUpperCase();
  const isUnsafe = method !== "GET" && method !== "HEAD" && method !== "OPTIONS";
  const csrf = isUnsafe ? getCsrfToken() || (await ensureCsrfToken()) : "";
  const res = await fetch(`${API_BASE}${path}`, {
    ...init,
    credentials: "include",
    headers: {
      "Accept": "application/json",
      ...(csrf ? { "X-CSRFToken": csrf } : {}),
      ...(init?.headers || {}),
    },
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
  const data = await res.json();
  if (data && typeof data === "object" && typeof (data as Record<string, unknown>).csrf_token === "string") {
    csrfToken = (data as Record<string, string>).csrf_token;
  }
  return data as T;
}

export const api = {
  ensureCsrf: () => request<{ csrf: string; csrf_token?: string }>("/v1/staff/login/"),
  validateTable: (token: string) =>
    request<{ valid: boolean; table_number: number; table_label?: string; error?: string }>(
      `/v1/tables/validate/${token}/`
    ),
  createTableSession: (token: string) =>
    request<{ id: string }>("/v1/sessions/", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ token }),
    }),
  getTableSession: () => request<{ id: string; table_number: number }>("/v1/sessions/me/"),
  getRestaurant: () => request<Restaurant>("/v1/restaurant/"),
  getMenu: () => request<MenuCategory[]>("/v1/menu/"),
  getOrders: () => request<Order[]>("/v1/orders/"),
  placeOrder: (
    lines: { menuItemId: number; quantity: number; note?: string }[],
    idempotencyKey: string,
    note?: string
  ) =>
    request<Order>("/v1/orders/", {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
        "Idempotency-Key": idempotencyKey,
      },
      body: JSON.stringify({
        note: note || "",
        items: lines.map((line) => ({
          menu_item_id: line.menuItemId,
          quantity: line.quantity,
          note: line.note || "",
        })),
      }),
    }),
  cancelOrder: (id: number) =>
    request<Order>(`/v1/orders/${id}/cancel/`, { method: "POST" }),
  callWaiter: () =>
    request<{ id: number; status: string }>("/v1/tables/call-waiter/", {
      method: "POST",
    }),
  getCurrentBill: () => request<CurrentBillResponse>("/v1/bills/current/"),
  requestBill: (opts?: { whatsapp_number?: string; whatsapp_consent?: boolean }) =>
    request<BillRequest>("/v1/bills/request/", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(opts || {}),
    }),
  createRazorpayOrder: (billId: number) =>
    request<{
      key_id: string;
      order_id: string;
      amount_paise: number;
      currency: string;
      invoice_number: string;
    }>(`/v1/bills/${billId}/pay/razorpay/`, { method: "POST" }),
  staffLogin: (username: string, password: string) =>
    request<StaffUser>("/v1/staff/login/", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ username, password }),
    }),
  staffLogout: () => request<{ status: string }>("/v1/staff/logout/", { method: "POST" }),
  staffMe: () => request<StaffUser>("/v1/staff/me/"),
  staffChangePassword: (current_password: string, new_password: string) =>
    request<StaffUser>("/v1/staff/change-password/", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ current_password, new_password }),
    }),
  getAdminSettings: () => request<AdminSettings>("/v1/admin/settings/"),
  updateAdminSettings: (payload: Partial<AdminSettings>) =>
    request<AdminSettings>("/v1/admin/settings/", {
      method: "PATCH",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    }),
  getAdminStaff: () => request<StaffUser[]>("/v1/admin/staff/"),
  createAdminStaff: (payload: { username: string; password: string; role: StaffRole }) =>
    request<StaffUser>("/v1/admin/staff/", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    }),
  updateAdminStaff: (id: number, payload: { role?: StaffRole; is_active?: boolean; new_password?: string }) =>
    request<StaffUser>(`/v1/admin/staff/${id}/`, {
      method: "PATCH",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    }),
  getAdminAnalytics: (period: AnalyticsPeriod) =>
    request<DashboardAnalytics>(`/v1/admin/analytics/?period=${period}`),
  getAdminHistory: (kind: HistoryKind, queryString: string) =>
    request<PaginatedResponse<Record<string, unknown>>>(`/v1/admin/history/${kind}/?${queryString}`),
  getAdminOrderDetail: (id: number) =>
    request<Order>(`/v1/admin/history/orders/${id}/`),
  getAdminBillDetail: (id: number) =>
    request<Bill>(`/v1/admin/history/bills/${id}/`),
  getAdminMenu: () =>
    request<{ categories: AdminMenuCategory[]; audit_logs: MenuAuditEntry[] }>("/v1/admin/menu/"),
  createAdminCategory: (payload: { name: string; sort_order?: number }) =>
    request<AdminMenuCategory>("/v1/admin/menu/categories/", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    }),
  updateAdminCategory: (id: number, payload: { name?: string; sort_order?: number; is_archived?: boolean }) =>
    request<AdminMenuCategory>(`/v1/admin/menu/categories/${id}/`, {
      method: "PATCH",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    }),
  createAdminMenuItem: (payload: Partial<AdminMenuItem> & { category_id: number; name: string; price_paise: number }) =>
    request<AdminMenuItem>("/v1/admin/menu/items/", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    }),
  updateAdminMenuItem: (id: number, payload: Partial<AdminMenuItem>) =>
    request<AdminMenuItem>(`/v1/admin/menu/items/${id}/`, {
      method: "PATCH",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    }),
  bulkAdjustPrices: (payload: { percent: number; category_id?: number; preview: boolean }) =>
    request<{
      preview: boolean;
      changes: { id: number; name: string; old_price_paise: number; new_price_paise: number }[];
    }>("/v1/admin/menu/items/bulk-price/", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    }),
  reorderMenuItems: (item_ids: number[]) =>
    request<{ status: string }>("/v1/admin/menu/items/reorder/", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ item_ids }),
    }),
  uploadMenuItemImage: (id: number, file: File) => {
    const formData = new FormData();
    formData.append("image", file);
    return request<AdminMenuItem>(`/v1/admin/menu/items/${id}/image/`, {
      method: "POST",
      body: formData,
    });
  },
  revertMenuItemImage: (id: number) =>
    request<AdminMenuItem>(`/v1/admin/menu/items/${id}/revert-image/`, {
      method: "POST",
    }),
  getLiveBanners: () => request<AdminBanner[]>("/v1/banners/"),
  getReviews: () => request<ReviewsResponse>("/v1/reviews/"),
  submitReview: (payload: { rating: number; comment: string; customer_name?: string }) =>
    request<Review>("/v1/reviews/", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    }),
  getAdminBanners: () => request<AdminBanner[]>("/v1/admin/banners/"),
  createAdminBanner: (payload: Partial<AdminBanner>) =>
    request<AdminBanner>("/v1/admin/banners/", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    }),
  updateAdminBanner: (id: number, payload: Partial<AdminBanner>) =>
    request<AdminBanner>(`/v1/admin/banners/${id}/`, {
      method: "PATCH",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    }),
  deleteAdminBanner: (id: number) =>
    request<void>(`/v1/admin/banners/${id}/`, { method: "DELETE" }),
  getAdminOffers: () => request<AdminOffer[]>("/v1/admin/offers/"),
  createAdminOffer: (payload: Partial<AdminOffer>) =>
    request<AdminOffer>("/v1/admin/offers/", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    }),
  updateAdminOffer: (id: number, payload: Partial<AdminOffer>) =>
    request<AdminOffer>(`/v1/admin/offers/${id}/`, {
      method: "PATCH",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    }),
  getAdminTableQrs: () => request<AdminTableQr[]>("/v1/admin/tables/qrs/"),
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
