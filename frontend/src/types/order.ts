export type OrderLine = {
  name: string;
  price_paise: number;
  quantity: number;
  line_total_paise: number;
};

export type Order = {
  id: number;
  status: string;
  table_number: number;
  total_paise: number;
  item_count: number;
  created_at: string;
  items: OrderLine[];
};
