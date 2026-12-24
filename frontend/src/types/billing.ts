export type BillLine = {
  name: string;
  unit_price_paise: number;
  quantity: number;
  line_total_paise: number;
};

export type Bill = {
  id: number;
  invoice_number: string;
  financial_year: string;
  status: string;
  table_number: number;
  restaurant_name: string;
  restaurant_address: string;
  restaurant_phone: string;
  restaurant_email: string;
  gst_number: string;
  fssai_number: string;
  subtotal_paise: number;
  discount_paise: number;
  tax_rate_percent: string;
  gst_inclusive: boolean;
  cgst_paise: number;
  sgst_paise: number;
  round_off_paise: number;
  total_paise: number;
  created_at: string;
  lines: BillLine[];
};

export type BillRequest = {
  id: number;
  table_session_id: number;
  table_number: number;
  status: string;
  requested_by_staff: boolean;
  created_at: string;
};

export type CurrentBillResponse = {
  bill_requested: boolean;
  bill_request: BillRequest | null;
  bill: Bill | null;
  ebill_url?: string | null;
};
