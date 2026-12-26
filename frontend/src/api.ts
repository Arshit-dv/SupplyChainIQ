import type {
  FilterOptions,
  FilterState,
  LogisticsResponse,
  OverviewResponse,
  PaginatedOrdersResponse,
  Phase4AnalyticsResponse,
  ProductsResponse,
  ProvenanceResponse,
  TrendPoint,
} from './types';

const RAW_API_BASE = (import.meta.env.VITE_API_BASE_URL as string | undefined) || 'http://127.0.0.1:8000/api/v1';
const TRIMMED_BASE = RAW_API_BASE.replace(/\/+$/, '');
const API_BASE = TRIMMED_BASE.endsWith('/api/v1') ? TRIMMED_BASE : `${TRIMMED_BASE}/api/v1`;

function buildQuery(filters: Partial<FilterState>, extra?: Record<string, string | number | undefined>): string {
  const params = new URLSearchParams();
  Object.entries(filters).forEach(([k, v]) => {
    if (v && v.trim() !== '') params.set(k, v.trim());
  });
  if (extra) {
    Object.entries(extra).forEach(([k, v]) => {
      if (v !== undefined && String(v).trim() !== '') params.set(k, String(v).trim());
    });
  }
  const q = params.toString();
  return q ? `?${q}` : '';
}

async function fetchJson<T>(path: string): Promise<T> {
  const res = await fetch(`${API_BASE}${path}`);
  if (!res.ok) {
    throw new Error(`Request failed (${res.status}) for ${path}`);
  }
  return res.json() as Promise<T>;
}

export const api = {
  filters: () => fetchJson<FilterOptions>('/filters'),
  overview: (filters: FilterState) => fetchJson<OverviewResponse>(`/overview${buildQuery(filters)}`),
  trends: (filters: FilterState) => fetchJson<TrendPoint[]>(`/trends${buildQuery(filters)}`),
  logistics: (filters: FilterState) => fetchJson<LogisticsResponse>(`/logistics${buildQuery(filters)}`),
  products: (filters: FilterState, limit = 20) =>
    fetchJson<ProductsResponse>(`/products${buildQuery(filters, { limit })}`),
  orders: (filters: FilterState, page: number, pageSize: number, sort: string, search: string) =>
    fetchJson<PaginatedOrdersResponse>(
      `/orders${buildQuery(filters, { page, page_size: pageSize, sort, search })}`
    ),
  provenance: () => fetchJson<ProvenanceResponse>('/provenance'),
  phase4Analytics: () => fetchJson<Phase4AnalyticsResponse>('/analytics/phase4'),
};
