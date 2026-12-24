export type OrderLine = {
  name: string;
  price_paise: number;
  quantity: number;
  note?: string;
  line_total_paise: number;
};

export type OrderEvent = {
  id: number;
  actor_name: string;
  from_status: string;
  to_status: string;
  note: string;
  created_at: string;
};

export type Order = {
  id: number;
  status: string;
  payment_status?: string;
  paid_at?: string | null;
  table_number: number;
  total_paise: number;
  note?: string;
  cancel_reason?: string;
  item_count: number;
  created_at: string;
  items: OrderLine[];
  events?: OrderEvent[];
};
