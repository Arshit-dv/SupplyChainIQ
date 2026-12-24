export interface FilterState {
  market: string;
  shipping_mode: string;
  department: string;
  delivery_status: string;
  year: string;
}

export interface FilterOptions {
  markets: string[];
  shipping_modes: string[];
  departments: string[];
  delivery_statuses: string[];
  years: number[];
}

export interface OverviewKPIs {
  total_order_items: number;
  total_orders: number;
  total_sales: number;
  net_revenue: number;
  total_profit: number;
  avg_order_item_value: number;
  profit_margin_pct: number;
  late_delivery_rate_pct: number;
  avg_shipping_days_real: number;
  avg_shipping_days_scheduled: number;
  negative_profit_items: number;
}

export interface BreakdownItem {
  label: string;
  sales: number;
  profit: number;
  order_items: number;
  late_delivery_rate_pct?: number | null;
  avg_days_real?: number | null;
  avg_days_scheduled?: number | null;
}

export interface OverviewResponse {
  kpis: OverviewKPIs;
  by_market: BreakdownItem[];
  by_shipping_mode: BreakdownItem[];
}

export interface TrendPoint {
  period: string;
  sales: number;
  profit: number;
  order_items: number;
  orders: number;
  late_delivery_rate_pct: number;
}

export interface LogisticsResponse {
  by_delivery_status: BreakdownItem[];
  by_shipping_mode: BreakdownItem[];
  by_region: BreakdownItem[];
  shipping_delay_histogram: Array<{ delay_days: string; order_items: number }>;
}

export interface ProductItem {
  product_card_id: number;
  product_name: string;
  category_id: number;
  category_name: string;
  department_name: string;
  product_price: number;
  units_sold: number;
  sales: number;
  profit: number;
  profit_margin_pct: number;
}

export interface ProductsResponse {
  by_department: BreakdownItem[];
  top_products: ProductItem[];
}

export interface OrderItemRecord {
  order_item_id: number;
  order_id: number;
  order_ts: string;
  shipping_ts: string | null;
  product_name: string;
  category_name: string;
  department_name: string;
  market: string;
  order_region: string;
  order_country: string;
  order_city: string;
  customer_segment: string;
  payment_type: string;
  shipping_mode: string;
  order_status: string;
  delivery_status: string;
  late_delivery_risk: boolean;
  days_shipping_real: number;
  days_shipment_scheduled: number;
  item_quantity: number;
  item_product_price: number;
  sales: number;
  item_discount: number;
  item_total: number;
  order_profit: number;
}

export interface PaginatedOrdersResponse {
  items: OrderItemRecord[];
  page: number;
  page_size: number;
  total: number;
  total_pages: number;
}

export interface SourceRegistryEntry {
  source_id: string;
  display_name: string;
  source_url: string;
  licence: string;
  version_label: string | null;
  retrieval_date: string | null;
  file_name: string | null;
  file_size_bytes: number | null;
  sha256_checksum: string | null;
  encoding: string | null;
  grain_note: string;
  known_limits: string | null;
  approved: boolean;
}

export interface EtlRunEntry {
  run_id: number;
  source_id: string;
  pipeline_name: string;
  status: string;
  started_at: string;
  finished_at: string | null;
  rows_read: number;
  rows_loaded: number;
  rows_rejected: number;
  raw_object_key: string | null;
  error_message: string | null;
}

export interface ProvenanceResponse {
  sources: SourceRegistryEntry[];
  etl_runs: EtlRunEntry[];
  warehouse_row_counts: Record<string, number>;
}
