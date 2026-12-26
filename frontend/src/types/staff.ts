export type StaffRole = "owner" | "cashier" | "kitchen";

export type StaffUser = {
  id: number;
  username: string;
  is_active: boolean;
  is_superuser: boolean;
  role: StaffRole;
  must_change_password: boolean;
  date_joined: string;
};

export type AdminSettings = {
  name: string;
  tagline: string;
  address: string;
  phone: string | null;
  email: string | null;
  gst_number: string | null;
  fssai_number: string | null;
  gst_rate_percent: string | null;
  gst_inclusive: boolean;
  default_idle_timeout_minutes: number;
  table_pin_enabled: boolean;
  table_count: number;
};

export type AnalyticsPeriod = "daily" | "weekly" | "monthly";
export type HistoryKind = "orders" | "bills" | "payments" | "sessions";

export type DashboardAnalytics = {
  today: {
    revenue_paise: number;
    bill_count: number;
    avg_bill_paise: number;
    order_count: number;
  };
  top_items: { name: string; quantity: number; revenue_paise: number }[];
  bottom_items: { name: string; quantity: number; revenue_paise: number }[];
  revenue_by_category: { category: string; quantity: number; revenue_paise: number }[];
  peak_hours: { hour: number; order_count: number; revenue_paise: number }[];
  payment_split: { method: string; count: number; amount_paise: number }[];
  period: AnalyticsPeriod;
  trends: { period: string; bill_count: number; revenue_paise: number }[];
};

export type PaginatedResponse<T> = {
  count: number;
  next: string | null;
  previous: string | null;
  results: T[];
};

export type AdminMenuItem = {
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
  sort_order: number;
  category_id: number;
  category_name: string;
  is_archived: boolean;
};

export type AdminMenuCategory = {
  id: number;
  name: string;
  slug: string;
  sort_order: number;
  is_archived: boolean;
  items: AdminMenuItem[];
};

export type MenuAuditEntry = {
  id: number;
  item_name: string;
  actor: string;
  field_name: string;
  old_value: string;
  new_value: string;
  created_at: string;
};

export type AdminOffer = {
  id: number;
  name: string;
  discount_type: "percent" | "flat";
  discount_value: number;
  min_order_paise: number;
  valid_from: string;
  valid_until: string;
  applicable_item_ids: number[];
  applicable_category_ids: number[];
  is_active: boolean;
  created_at: string;
};

export type AdminBanner = {
  id: number;
  title: string;
  subtitle: string;
  discount_label: string;
  image_url: string | null;
  layout: "typographic" | "image";
  theme_variant: "ink" | "leaf" | "turmeric" | "clay";
  cta_type: "none" | "item" | "category";
  cta_item: number | null;
  cta_item_slug: string | null;
  cta_category: number | null;
  cta_category_slug: string | null;
  offer: number | null;
  starts_at: string;
  ends_at: string;
  priority: number;
  is_active: boolean;
  state: "draft" | "scheduled" | "live" | "expired";
  created_at: string;
};

export type AdminTableQr = {
  id: number;
  number: number;
  label: string;
  active: boolean;
  qr_url: string;
  qr_data_url: string;
};
