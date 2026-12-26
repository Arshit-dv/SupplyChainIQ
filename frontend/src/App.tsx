import { useEffect, useMemo, useState } from 'react';
import {
  Activity,
  AlertCircle,
  BookOpen,
  ChevronLeft,
  ChevronRight,
  Clock,
  Compass,
  FileSearch,
  Layers,
  Package,
  RotateCcw,
  Search,
  TrendingUp,
  Truck,
} from 'lucide-react';
import {
  Area,
  AreaChart,
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  Legend,
  Line,
  LineChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts';
import { api } from './api';
import {
  formatCompactCurrency,
  formatCurrency,
  formatDateShort,
  formatInt,
  formatPct,
} from './format';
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

type TabKey = 'overview' | 'logistics' | 'products' | 'mining' | 'explorer' | 'provenance';

const EMPTY_FILTERS: FilterState = {
  market: '',
  shipping_mode: '',
  department: '',
  delivery_status: '',
  year: '',
};

const PALETTE = {
  slate: '#6c98a8',
  terracotta: '#ce785b',
  sage: '#7aa089',
  ochre: '#c9a45a',
  plum: '#a47e90',
  ink: '#e6dfd3',
  rule: '#3a352e',
  muted: '#8c8375',
};

const BAR_COLORS = [PALETTE.slate, PALETTE.terracotta, PALETTE.sage, PALETTE.ochre, PALETTE.plum];

const TOOLTIP_STYLE = {
  backgroundColor: '#25221e',
  border: '1px solid #524b41',
  borderRadius: '2px',
  fontSize: '12px',
  fontFamily: "'IBM Plex Mono', monospace",
  color: '#e6dfd3',
};

function hasActiveFilters(filters: FilterState): boolean {
  return Object.values(filters).some((v) => v !== '');
}

export default function App() {
  const [tab, setTab] = useState<TabKey>('overview');
  const [filters, setFilters] = useState<FilterState>(EMPTY_FILTERS);
  const [filterOpts, setFilterOpts] = useState<FilterOptions | null>(null);

  const [overview, setOverview] = useState<OverviewResponse | null>(null);
  const [trends, setTrends] = useState<TrendPoint[]>([]);
  const [logistics, setLogistics] = useState<LogisticsResponse | null>(null);
  const [products, setProducts] = useState<ProductsResponse | null>(null);
  const [orders, setOrders] = useState<PaginatedOrdersResponse | null>(null);
  const [provenance, setProvenance] = useState<ProvenanceResponse | null>(null);
  const [mining, setMining] = useState<Phase4AnalyticsResponse | null>(null);
  const [ruleLevel, setRuleLevel] = useState<'category' | 'product'>('category');
  const [forecastMetric, setForecastMetric] = useState<'sales' | 'orders'>('sales');

  const [page, setPage] = useState(1);
  const [sort, setSort] = useState('order_ts_desc');
  const [searchInput, setSearchInput] = useState('');
  const [searchQuery, setSearchQuery] = useState('');

  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    api
      .filters()
      .then(setFilterOpts)
      .catch(() => {
        // Handled cleanly by active tab error state when API is offline.
      });
  }, []);

  useEffect(() => {
    setPage(1);
  }, [filters, sort, searchQuery]);

  useEffect(() => {
    let cancelled = false;
    setLoading(true);
    setError(null);

    const run = async () => {
      try {
        if (tab === 'overview') {
          const [ov, tr] = await Promise.all([api.overview(filters), api.trends(filters)]);
          if (!cancelled) {
            setOverview(ov);
            setTrends(tr);
          }
        } else if (tab === 'logistics') {
          const lg = await api.logistics(filters);
          if (!cancelled) setLogistics(lg);
        } else if (tab === 'products') {
          const pr = await api.products(filters, 20);
          if (!cancelled) setProducts(pr);
        } else if (tab === 'explorer') {
          const ord = await api.orders(filters, page, 25, sort, searchQuery);
          if (!cancelled) setOrders(ord);
        } else if (tab === 'provenance') {
          const pv = await api.provenance();
          if (!cancelled) setProvenance(pv);
        } else if (tab === 'mining') {
          const mn = await api.phase4Analytics();
          if (!cancelled) setMining(mn);
        }
      } catch (err) {
        if (!cancelled) {
          setError(
            err instanceof Error
              ? err.message
              : 'Unable to reach the SupplyChainIQ API. Confirm the backend server is running.'
          );
        }
      } finally {
        if (!cancelled) setLoading(false);
      }
    };

    run();
    return () => {
      cancelled = true;
    };
  }, [tab, filters, page, sort, searchQuery]);

  const navItems: Array<{ key: TabKey; label: string; icon: typeof Compass }> = useMemo(
    () => [
      { key: 'overview', label: 'Overview', icon: Compass },
      { key: 'logistics', label: 'Order & Logistics', icon: Truck },
      { key: 'products', label: 'Products', icon: Package },
      { key: 'mining', label: 'Data Mining', icon: Activity },
      { key: 'explorer', label: 'Data Explorer', icon: FileSearch },
      { key: 'provenance', label: 'Provenance', icon: BookOpen },
    ],
    []
  );

  const updateFilter = (key: keyof FilterState, value: string) => {
    setFilters((prev) => ({ ...prev, [key]: value }));
  };

  return (
    <div className="app-shell">
      {/* Masthead */}
      <header className="masthead">
        <div>
          <h1 className="brand-title">SupplyChainIQ</h1>
          <p className="brand-subtitle">
            Order fulfilment, logistics variance, and product demand analytics.
          </p>
        </div>
        <div className="edition-stamp">
          <div>
            <strong>DataCo Smart Supply Chain</strong>
          </div>
          <div>2015 – 2018</div>
        </div>
      </header>

      {/* Navigation */}
      <nav className="nav-bar" aria-label="Primary sections">
        <div className="tabs">
          {navItems.map(({ key, label, icon: Icon }) => (
            <button
              key={key}
              type="button"
              className={`tab-btn ${tab === key ? 'active' : ''}`}
              onClick={() => setTab(key)}
            >
              <Icon size={15} strokeWidth={1.6} />
              <span>{label}</span>
            </button>
          ))}
        </div>
      </nav>

      {/* Shared filter strip (hidden on provenance & precomputed data mining) */}
      {tab !== 'provenance' && tab !== 'mining' && (
        <section className="filter-strip" aria-label="Analytical filters">
          <div className="filter-field">
            <label htmlFor="f-market">Market</label>
            <select
              id="f-market"
              value={filters.market}
              onChange={(e) => updateFilter('market', e.target.value)}
            >
              <option value="">All markets</option>
              {filterOpts?.markets.map((m) => (
                <option key={m} value={m}>
                  {m}
                </option>
              ))}
            </select>
          </div>
          <div className="filter-field">
            <label htmlFor="f-mode">Shipping Mode</label>
            <select
              id="f-mode"
              value={filters.shipping_mode}
              onChange={(e) => updateFilter('shipping_mode', e.target.value)}
            >
              <option value="">All modes</option>
              {filterOpts?.shipping_modes.map((m) => (
                <option key={m} value={m}>
                  {m}
                </option>
              ))}
            </select>
          </div>
          <div className="filter-field">
            <label htmlFor="f-dept">Department</label>
            <select
              id="f-dept"
              value={filters.department}
              onChange={(e) => updateFilter('department', e.target.value)}
            >
              <option value="">All departments</option>
              {filterOpts?.departments.map((d) => (
                <option key={d} value={d}>
                  {d}
                </option>
              ))}
            </select>
          </div>
          <div className="filter-field">
            <label htmlFor="f-status">Delivery Status</label>
            <select
              id="f-status"
              value={filters.delivery_status}
              onChange={(e) => updateFilter('delivery_status', e.target.value)}
            >
              <option value="">All statuses</option>
              {filterOpts?.delivery_statuses.map((s) => (
                <option key={s} value={s}>
                  {s}
                </option>
              ))}
            </select>
          </div>
          <div className="filter-field" style={{ minWidth: 110 }}>
            <label htmlFor="f-year">Order Year</label>
            <select
              id="f-year"
              value={filters.year}
              onChange={(e) => updateFilter('year', e.target.value)}
            >
              <option value="">All years</option>
              {filterOpts?.years.map((y) => (
                <option key={y} value={String(y)}>
                  {y}
                </option>
              ))}
            </select>
          </div>
          {hasActiveFilters(filters) && (
            <button
              type="button"
              className="reset-btn"
              onClick={() => setFilters(EMPTY_FILTERS)}
            >
              <RotateCcw size={12} strokeWidth={1.6} />
              <span>Reset</span>
            </button>
          )}
        </section>
      )}

      {error && (
        <div className="notice-banner" role="alert">
          <AlertCircle size={17} strokeWidth={1.6} style={{ color: PALETTE.terracotta, flexShrink: 0, marginTop: 2 }} />
          <div>
            <strong>API unavailable.</strong> {error} Start the backend with{' '}
            <code style={{ fontFamily: 'var(--font-mono)', fontSize: '12px' }}>
              .\.venv\Scripts\python.exe -m uvicorn app.main:app --app-dir backend --reload
            </code>
          </div>
        </div>
      )}

      {loading && <div className="loading-state">Retrieving ledger records from PostgreSQL…</div>}

      {/* ---------------- OVERVIEW ---------------- */}
      {!loading && !error && tab === 'overview' && overview && (
        <main className="page-section">
          <div className="section-heading">
            <h2>Executive Ledger</h2>
            <span className="section-note">
              Grain: 1 order line item · {formatInt(overview.kpis.total_orders)} distinct orders
            </span>
          </div>

          <div className="kpi-ledger">
            <div className="kpi-cell">
              <div className="kpi-label">
                <TrendingUp size={12} strokeWidth={1.6} />
                <span>Gross Sales</span>
              </div>
              <div className="kpi-value">{formatCompactCurrency(overview.kpis.total_sales)}</div>
              <div className="kpi-meta">Net: {formatCompactCurrency(overview.kpis.net_revenue)}</div>
            </div>
            <div className="kpi-cell">
              <div className="kpi-label">
                <Layers size={12} strokeWidth={1.6} />
                <span>Total Profit</span>
              </div>
              <div className="kpi-value">{formatCompactCurrency(overview.kpis.total_profit)}</div>
              <div className="kpi-meta">
                Margin {formatPct(overview.kpis.profit_margin_pct)} ·{' '}
                {formatInt(overview.kpis.negative_profit_items)} loss lines
              </div>
            </div>
            <div className="kpi-cell">
              <div className="kpi-label">
                <Package size={12} strokeWidth={1.6} />
                <span>Order Line Items</span>
              </div>
              <div className="kpi-value">{formatInt(overview.kpis.total_order_items)}</div>
              <div className="kpi-meta">
                Avg line {formatCurrency(overview.kpis.avg_order_item_value)}
              </div>
            </div>
            <div className="kpi-cell">
              <div className="kpi-label">
                <Clock size={12} strokeWidth={1.6} />
                <span>Late Delivery Rate</span>
              </div>
              <div className="kpi-value">{formatPct(overview.kpis.late_delivery_rate_pct)}</div>
              <div className="kpi-meta">
                Actual {overview.kpis.avg_shipping_days_real.toFixed(2)}d vs{' '}
                {overview.kpis.avg_shipping_days_scheduled.toFixed(2)}d sched.
              </div>
            </div>
          </div>

          <div className="grid-wide-narrow">
            <div className="panel">
              <div className="panel-header">
                <h3 className="panel-title">Monthly Sales &amp; Profit Cadence</h3>
                <span className="panel-caption">USD · Order Date</span>
              </div>
              <div style={{ width: '100%', height: 290 }}>
                <ResponsiveContainer>
                  <AreaChart data={trends} margin={{ top: 8, right: 12, left: 0, bottom: 0 }}>
                    <CartesianGrid stroke={PALETTE.rule} strokeDasharray="3 3" vertical={false} />
                    <XAxis
                      dataKey="period"
                      tick={{ fontSize: 10.5, fill: PALETTE.muted, fontFamily: 'IBM Plex Mono' }}
                      tickLine={false}
                      axisLine={{ stroke: PALETTE.rule }}
                      minTickGap={24}
                    />
                    <YAxis
                      tickFormatter={(v) => formatCompactCurrency(Number(v))}
                      tick={{ fontSize: 10.5, fill: PALETTE.muted, fontFamily: 'IBM Plex Mono' }}
                      tickLine={false}
                      axisLine={false}
                      width={62}
                    />
                    <Tooltip
                      contentStyle={TOOLTIP_STYLE}
                      formatter={(val: number, name: string) => [formatCurrency(val), name]}
                    />
                    <Legend wrapperStyle={{ fontSize: 11, fontFamily: 'IBM Plex Mono' }} />
                    <Area
                      type="monotone"
                      dataKey="sales"
                      name="Sales"
                      stroke={PALETTE.slate}
                      fill={PALETTE.slate}
                      fillOpacity={0.22}
                      strokeWidth={2}
                    />
                    <Area
                      type="monotone"
                      dataKey="profit"
                      name="Profit"
                      stroke={PALETTE.sage}
                      fill={PALETTE.sage}
                      fillOpacity={0.2}
                      strokeWidth={1.75}
                    />
                  </AreaChart>
                </ResponsiveContainer>
              </div>
            </div>

            <div className="panel">
              <div className="panel-header">
                <h3 className="panel-title">Sales by Market</h3>
                <span className="panel-caption">5 Regions</span>
              </div>
              <div style={{ width: '100%', height: 290 }}>
                <ResponsiveContainer>
                  <BarChart
                    data={overview.by_market}
                    layout="vertical"
                    margin={{ top: 4, right: 16, left: 8, bottom: 0 }}
                  >
                    <CartesianGrid stroke={PALETTE.rule} strokeDasharray="3 3" horizontal={false} />
                    <XAxis
                      type="number"
                      tickFormatter={(v) => formatCompactCurrency(Number(v))}
                      tick={{ fontSize: 10, fill: PALETTE.muted, fontFamily: 'IBM Plex Mono' }}
                      axisLine={{ stroke: PALETTE.rule }}
                      tickLine={false}
                    />
                    <YAxis
                      type="category"
                      dataKey="label"
                      width={86}
                      tick={{ fontSize: 11, fill: PALETTE.ink, fontFamily: 'IBM Plex Sans' }}
                      axisLine={false}
                      tickLine={false}
                    />
                    <Tooltip
                      contentStyle={TOOLTIP_STYLE}
                      formatter={(val: number) => [formatCurrency(val), 'Sales']}
                    />
                    <Bar dataKey="sales" radius={[0, 2, 2, 0]} barSize={22}>
                      {overview.by_market.map((entry, idx) => (
                        <Cell key={entry.label} fill={BAR_COLORS[idx % BAR_COLORS.length]} />
                      ))}
                    </Bar>
                  </BarChart>
                </ResponsiveContainer>
              </div>
            </div>
          </div>

          <div className="panel" style={{ marginTop: 20 }}>
            <div className="panel-header">
              <h3 className="panel-title">Shipping Mode Summary</h3>
              <span className="panel-caption">Scheduled vs actual transit</span>
            </div>
            <div className="table-wrap">
              <table className="ledger-table">
                <thead>
                  <tr>
                    <th>Shipping Mode</th>
                    <th className="num">Line Items</th>
                    <th className="num">Gross Sales</th>
                    <th className="num">Profit</th>
                    <th className="num">Avg Scheduled</th>
                    <th className="num">Avg Actual</th>
                    <th className="num">Late Rate</th>
                  </tr>
                </thead>
                <tbody>
                  {overview.by_shipping_mode.map((row) => (
                    <tr key={row.label}>
                      <td>{row.label}</td>
                      <td className="num">{formatInt(row.order_items)}</td>
                      <td className="num">{formatCurrency(row.sales)}</td>
                      <td className="num">{formatCurrency(row.profit)}</td>
                      <td className="num">{(row.avg_days_scheduled ?? 0).toFixed(2)} d</td>
                      <td className="num">{(row.avg_days_real ?? 0).toFixed(2)} d</td>
                      <td className="num">{formatPct(row.late_delivery_rate_pct ?? 0)}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>
        </main>
      )}

      {/* ---------------- LOGISTICS ---------------- */}
      {!loading && !error && tab === 'logistics' && logistics && (
        <main className="page-section">
          <div className="section-heading">
            <h2>Order &amp; Logistics Variance</h2>
            <span className="section-note">
              Note: 7,754 canceled shipments carry Late_delivery_risk = false in the source file
            </span>
          </div>

          <div className="grid-2">
            <div className="panel">
              <div className="panel-header">
                <h3 className="panel-title">Delivery Status Distribution</h3>
                <span className="panel-caption">Line items</span>
              </div>
              <div style={{ width: '100%', height: 260 }}>
                <ResponsiveContainer>
                  <BarChart data={logistics.by_delivery_status} margin={{ top: 8, right: 12, left: 0, bottom: 0 }}>
                    <CartesianGrid stroke={PALETTE.rule} strokeDasharray="3 3" vertical={false} />
                    <XAxis
                      dataKey="label"
                      tick={{ fontSize: 10.5, fill: PALETTE.ink, fontFamily: 'IBM Plex Sans' }}
                      tickLine={false}
                      axisLine={{ stroke: PALETTE.rule }}
                    />
                    <YAxis
                      tick={{ fontSize: 10.5, fill: PALETTE.muted, fontFamily: 'IBM Plex Mono' }}
                      tickLine={false}
                      axisLine={false}
                    />
                    <Tooltip
                      contentStyle={TOOLTIP_STYLE}
                      formatter={(val: number) => [formatInt(val), 'Line items']}
                    />
                    <Bar dataKey="order_items" radius={[2, 2, 0, 0]} barSize={36}>
                      {logistics.by_delivery_status.map((entry, idx) => (
                        <Cell
                          key={entry.label}
                          fill={
                            entry.label === 'Late delivery'
                              ? PALETTE.terracotta
                              : BAR_COLORS[(idx + 2) % BAR_COLORS.length]
                          }
                        />
                      ))}
                    </Bar>
                  </BarChart>
                </ResponsiveContainer>
              </div>
            </div>

            <div className="panel">
              <div className="panel-header">
                <h3 className="panel-title">Transit Delay Spread (Actual − Scheduled)</h3>
                <span className="panel-caption">Days</span>
              </div>
              <div style={{ width: '100%', height: 260 }}>
                <ResponsiveContainer>
                  <BarChart
                    data={logistics.shipping_delay_histogram}
                    margin={{ top: 8, right: 12, left: 0, bottom: 0 }}
                  >
                    <CartesianGrid stroke={PALETTE.rule} strokeDasharray="3 3" vertical={false} />
                    <XAxis
                      dataKey="delay_days"
                      tick={{ fontSize: 11, fill: PALETTE.ink, fontFamily: 'IBM Plex Mono' }}
                      tickLine={false}
                      axisLine={{ stroke: PALETTE.rule }}
                    />
                    <YAxis
                      tick={{ fontSize: 10.5, fill: PALETTE.muted, fontFamily: 'IBM Plex Mono' }}
                      tickLine={false}
                      axisLine={false}
                    />
                    <Tooltip
                      contentStyle={TOOLTIP_STYLE}
                      formatter={(val: number) => [formatInt(val), 'Line items']}
                    />
                    <Bar dataKey="order_items" fill={PALETTE.slate} radius={[2, 2, 0, 0]} barSize={28} />
                  </BarChart>
                </ResponsiveContainer>
              </div>
            </div>
          </div>

          <div className="panel" style={{ marginTop: 20 }}>
            <div className="panel-header">
              <h3 className="panel-title">Top 12 Order Regions by Volume</h3>
              <span className="panel-caption">Sorted by line items</span>
            </div>
            <div className="table-wrap">
              <table className="ledger-table">
                <thead>
                  <tr>
                    <th>Order Region</th>
                    <th className="num">Line Items</th>
                    <th className="num">Gross Sales</th>
                    <th className="num">Avg Scheduled</th>
                    <th className="num">Avg Actual</th>
                    <th className="num">Late Rate</th>
                  </tr>
                </thead>
                <tbody>
                  {logistics.by_region.map((r) => (
                    <tr key={r.label}>
                      <td>{r.label}</td>
                      <td className="num">{formatInt(r.order_items)}</td>
                      <td className="num">{formatCurrency(r.sales)}</td>
                      <td className="num">{(r.avg_days_scheduled ?? 0).toFixed(2)} d</td>
                      <td className="num">{(r.avg_days_real ?? 0).toFixed(2)} d</td>
                      <td className="num">
                        <span className={`tag ${(r.late_delivery_rate_pct ?? 0) > 55 ? 'late' : 'ontime'}`}>
                          {formatPct(r.late_delivery_rate_pct ?? 0)}
                        </span>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>
        </main>
      )}

      {/* ---------------- PRODUCTS ---------------- */}
      {!loading && !error && tab === 'products' && products && (
        <main className="page-section">
          <div className="section-heading">
            <h2>Product &amp; Department Catalogue</h2>
            <span className="section-note">
              Sales observations only — no on-hand inventory ledger exists in DataCo
            </span>
          </div>

          <div className="panel">
            <div className="panel-header">
              <h3 className="panel-title">Sales &amp; Profit by Department</h3>
              <span className="panel-caption">11 departments</span>
            </div>
            <div style={{ width: '100%', height: 290 }}>
              <ResponsiveContainer>
                <BarChart data={products.by_department} margin={{ top: 8, right: 12, left: 0, bottom: 24 }}>
                  <CartesianGrid stroke={PALETTE.rule} strokeDasharray="3 3" vertical={false} />
                  <XAxis
                    dataKey="label"
                    tick={{ fontSize: 10.5, fill: PALETTE.ink, fontFamily: 'IBM Plex Sans' }}
                    angle={-20}
                    textAnchor="end"
                    interval={0}
                    tickLine={false}
                    axisLine={{ stroke: PALETTE.rule }}
                  />
                  <YAxis
                    tickFormatter={(v) => formatCompactCurrency(Number(v))}
                    tick={{ fontSize: 10.5, fill: PALETTE.muted, fontFamily: 'IBM Plex Mono' }}
                    tickLine={false}
                    axisLine={false}
                    width={62}
                  />
                  <Tooltip
                    contentStyle={TOOLTIP_STYLE}
                    formatter={(val: number, name: string) => [formatCurrency(val), name]}
                  />
                  <Legend wrapperStyle={{ fontSize: 11, fontFamily: 'IBM Plex Mono', paddingTop: 12 }} />
                  <Bar dataKey="sales" name="Sales" fill={PALETTE.slate} radius={[2, 2, 0, 0]} />
                  <Bar dataKey="profit" name="Profit" fill={PALETTE.sage} radius={[2, 2, 0, 0]} />
                </BarChart>
              </ResponsiveContainer>
            </div>
          </div>

          <div className="panel" style={{ marginTop: 20 }}>
            <div className="panel-header">
              <h3 className="panel-title">Top 20 Products by Gross Sales</h3>
              <span className="panel-caption">Keyed by Product Card ID</span>
            </div>
            <div className="table-wrap">
              <table className="ledger-table">
                <thead>
                  <tr>
                    <th>ID</th>
                    <th>Product</th>
                    <th>Category (ID)</th>
                    <th>Department</th>
                    <th className="num">Unit Price</th>
                    <th className="num">Units</th>
                    <th className="num">Sales</th>
                    <th className="num">Profit</th>
                    <th className="num">Margin</th>
                  </tr>
                </thead>
                <tbody>
                  {products.top_products.map((p) => (
                    <tr key={p.product_card_id}>
                      <td className="mono">{p.product_card_id}</td>
                      <td>{p.product_name}</td>
                      <td>
                        {p.category_name} <span className="mono" style={{ color: PALETTE.muted }}>({p.category_id})</span>
                      </td>
                      <td>{p.department_name}</td>
                      <td className="num">{formatCurrency(p.product_price)}</td>
                      <td className="num">{formatInt(p.units_sold)}</td>
                      <td className="num">{formatCurrency(p.sales)}</td>
                      <td className={`num ${p.profit < 0 ? 'loss-text' : ''}`}>{formatCurrency(p.profit)}</td>
                      <td className="num">{formatPct(p.profit_margin_pct)}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>
        </main>
      )}

      {/* ---------------- DATA EXPLORER ---------------- */}
      {!loading && !error && tab === 'explorer' && orders && (
        <main className="page-section">
          <div className="section-heading">
            <h2>Underlying Order-Item Evidence</h2>
            <span className="section-note">
              Pseudonymous IDs only · No personal names, emails, or street addresses stored
            </span>
          </div>

          <div className="panel">
            <div className="explorer-toolbar">
              <form
                className="search-box"
                onSubmit={(e) => {
                  e.preventDefault();
                  setSearchQuery(searchInput);
                }}
              >
                <Search size={14} strokeWidth={1.6} style={{ color: PALETTE.muted }} />
                <input
                  type="text"
                  placeholder="Search product, city, country, or exact Order ID…"
                  value={searchInput}
                  onChange={(e) => setSearchInput(e.target.value)}
                />
              </form>

              <div className="filter-field" style={{ minWidth: 190 }}>
                <label htmlFor="sort-select" style={{ display: 'none' }}>
                  Sort order
                </label>
                <select id="sort-select" value={sort} onChange={(e) => setSort(e.target.value)}>
                  <option value="order_ts_desc">Order date (newest first)</option>
                  <option value="order_ts_asc">Order date (oldest first)</option>
                  <option value="sales_desc">Sales (highest first)</option>
                  <option value="profit_asc">Profit (lowest / losses first)</option>
                  <option value="profit_desc">Profit (highest first)</option>
                </select>
              </div>
            </div>

            <div className="table-wrap">
              <table className="ledger-table">
                <thead>
                  <tr>
                    <th>Item ID</th>
                    <th>Order ID</th>
                    <th>Order Date</th>
                    <th>Product</th>
                    <th>Destination</th>
                    <th>Mode</th>
                    <th>Status</th>
                    <th className="num">Days (R/S)</th>
                    <th className="num">Qty</th>
                    <th className="num">Sales</th>
                    <th className="num">Profit</th>
                  </tr>
                </thead>
                <tbody>
                  {orders.items.map((row) => (
                    <tr key={row.order_item_id}>
                      <td className="mono">{row.order_item_id}</td>
                      <td className="mono">{row.order_id}</td>
                      <td className="mono">{formatDateShort(row.order_ts)}</td>
                      <td>{row.product_name}</td>
                      <td>
                        {row.order_city}, {row.order_country}
                      </td>
                      <td>{row.shipping_mode}</td>
                      <td>
                        <span className={`tag ${row.late_delivery_risk ? 'late' : 'ontime'}`}>
                          {row.delivery_status}
                        </span>
                      </td>
                      <td className="num">
                        {row.days_shipping_real}/{row.days_shipment_scheduled}
                      </td>
                      <td className="num">{row.item_quantity}</td>
                      <td className="num">{formatCurrency(row.sales)}</td>
                      <td className={`num ${row.order_profit < 0 ? 'loss-text' : ''}`}>
                        {formatCurrency(row.order_profit)}
                      </td>
                    </tr>
                  ))}
                  {orders.items.length === 0 && (
                    <tr>
                      <td colSpan={11} style={{ textAlign: 'center', padding: 28, color: PALETTE.muted }}>
                        No order items match the current filters.
                      </td>
                    </tr>
                  )}
                </tbody>
              </table>
            </div>

            <div className="pager">
              <span>
                Page {orders.page} of {Math.max(orders.total_pages, 1)} · {formatInt(orders.total)} matching rows
              </span>
              <div className="pager-btns">
                <button type="button" disabled={orders.page <= 1} onClick={() => setPage((p) => p - 1)}>
                  <ChevronLeft size={13} strokeWidth={1.6} />
                  <span>Prev</span>
                </button>
                <button
                  type="button"
                  disabled={orders.page >= orders.total_pages}
                  onClick={() => setPage((p) => p + 1)}
                >
                  <span>Next</span>
                  <ChevronRight size={13} strokeWidth={1.6} />
                </button>
              </div>
            </div>
          </div>
        </main>
      )}

      {/* ---------------- DATA MINING (PHASE 4) ---------------- */}
      {!loading && !error && tab === 'mining' && mining && (() => {
        const fcBlock =
          forecastMetric === 'sales'
            ? mining.forecasting.sales_forecast
            : mining.forecasting.orders_forecast;
        const activeRules =
          ruleLevel === 'category'
            ? mining.association.category_level
            : mining.association.product_level;

        return (
          <main className="page-section">
            <div className="section-heading">
              <h2>Evaluated Data Mining — Methods B, C, D &amp; E</h2>
              <span className="section-note">
                {formatInt(mining.rows_analyzed)} clean rows · SHA {mining.source_sha256.slice(0, 12)}
              </span>
            </div>

            {/* Method C: Customer RFM + Logistics Clustering */}
            <div className="grid-wide-narrow" style={{ marginBottom: 20 }}>
              <div className="panel">
                <div className="panel-header">
                  <h3 className="panel-title">Method C · Customer Segments (K-Means, k={mining.clustering.selected_k})</h3>
                  <span className="panel-caption">
                    Silhouette {mining.clustering.selected_silhouette} · {formatInt(mining.clustering.customer_count)} customers
                  </span>
                </div>
                <div className="table-wrap">
                  <table className="ledger-table">
                    <thead>
                      <tr>
                        <th>Segment</th>
                        <th className="num">Customers</th>
                        <th className="num">Share</th>
                        <th className="num">Recency (d)</th>
                        <th className="num">Orders</th>
                        <th className="num">Avg Sales</th>
                        <th className="num">Late Rate</th>
                      </tr>
                    </thead>
                    <tbody>
                      {mining.clustering.clusters.map((c) => (
                        <tr key={c.cluster_id}>
                          <td>
                            <strong>{c.label}</strong>
                            <div style={{ fontSize: 11, color: PALETTE.muted }}>{c.top_segment}</div>
                          </td>
                          <td className="num">{formatInt(c.customer_count)}</td>
                          <td className="num">{c.share_pct.toFixed(1)}%</td>
                          <td className="num">{c.avg_recency_days.toFixed(0)}</td>
                          <td className="num">{c.avg_order_frequency.toFixed(2)}</td>
                          <td className="num">{formatCurrency(c.avg_monetary_sales)}</td>
                          <td className="num">{formatPct(c.avg_late_delivery_rate * 100)}</td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
                <p style={{ fontSize: 12, color: PALETTE.muted, marginTop: 10, marginBottom: 0 }}>
                  {mining.clustering.notes}
                </p>
              </div>

              <div className="panel">
                <div className="panel-header">
                  <h3 className="panel-title">Silhouette by k</h3>
                  <span className="panel-caption">StandardScaler</span>
                </div>
                <div style={{ width: '100%', height: 240 }}>
                  <ResponsiveContainer>
                    <BarChart data={mining.clustering.k_evaluations}>
                      <CartesianGrid stroke={PALETTE.rule} strokeDasharray="2 3" />
                      <XAxis dataKey="k" stroke={PALETTE.muted} fontSize={12} />
                      <YAxis stroke={PALETTE.muted} fontSize={12} domain={[0, 'auto']} />
                      <Tooltip contentStyle={TOOLTIP_STYLE} />
                      <Bar dataKey="silhouette_score" name="Silhouette" fill={PALETTE.slate} />
                    </BarChart>
                  </ResponsiveContainer>
                </div>
              </div>
            </div>

            {/* Method E: Chronological Demand Forecasting */}
            <div className="panel" style={{ marginBottom: 20 }}>
              <div className="panel-header">
                <div>
                  <h3 className="panel-title">Method E · Monthly Demand Forecasting (Chronological Holdout)</h3>
                  <span className="panel-caption">
                    Train: {fcBlock.train_range} · Test: {fcBlock.test_range}
                  </span>
                </div>
                <div style={{ display: 'flex', gap: 8 }}>
                  <button
                    type="button"
                    className={`tab-btn ${forecastMetric === 'sales' ? 'active' : ''}`}
                    onClick={() => setForecastMetric('sales')}
                  >
                    Sales ($)
                  </button>
                  <button
                    type="button"
                    className={`tab-btn ${forecastMetric === 'orders' ? 'active' : ''}`}
                    onClick={() => setForecastMetric('orders')}
                  >
                    Orders
                  </button>
                </div>
              </div>

              <div className="kpi-grid" style={{ marginBottom: 14 }}>
                <div className="kpi-card">
                  <div className="kpi-label">Holt-Winters MAPE</div>
                  <div className="kpi-value">{fcBlock.models.holt_winters.mape_pct.toFixed(2)}%</div>
                  <div className="kpi-sub">RMSE {formatInt(fcBlock.models.holt_winters.rmse)}</div>
                </div>
                <div className="kpi-card">
                  <div className="kpi-label">Seasonal Naive MAPE</div>
                  <div className="kpi-value">{fcBlock.models.seasonal_naive.mape_pct.toFixed(2)}%</div>
                  <div className="kpi-sub">RMSE {formatInt(fcBlock.models.seasonal_naive.rmse)}</div>
                </div>
                <div className="kpi-card">
                  <div className="kpi-label">3M Moving Avg MAPE</div>
                  <div className="kpi-value">{fcBlock.models.moving_avg_3m.mape_pct.toFixed(2)}%</div>
                  <div className="kpi-sub">RMSE {formatInt(fcBlock.models.moving_avg_3m.rmse)}</div>
                </div>
              </div>

              <div style={{ width: '100%', height: 270 }}>
                <ResponsiveContainer>
                  <LineChart data={fcBlock.series}>
                    <CartesianGrid stroke={PALETTE.rule} strokeDasharray="2 3" />
                    <XAxis dataKey="month" stroke={PALETTE.muted} fontSize={11} />
                    <YAxis
                      stroke={PALETTE.muted}
                      fontSize={11}
                      tickFormatter={(v) =>
                        forecastMetric === 'sales' ? formatCompactCurrency(Number(v)) : formatInt(Number(v))
                      }
                    />
                    <Tooltip contentStyle={TOOLTIP_STYLE} />
                    <Legend />
                    <Line type="monotone" dataKey="actual" name="Actual" stroke={PALETTE.ink} strokeWidth={2} dot={false} />
                    <Line
                      type="monotone"
                      dataKey="holt_winters"
                      name="Holt-Winters"
                      stroke={PALETTE.terracotta}
                      strokeWidth={2}
                      dot={{ r: 3 }}
                    />
                    <Line
                      type="monotone"
                      dataKey="seasonal_naive"
                      name="Seasonal Naive"
                      stroke={PALETTE.slate}
                      strokeDasharray="4 3"
                      strokeWidth={1.8}
                      dot={false}
                    />
                  </LineChart>
                </ResponsiveContainer>
              </div>
              <p style={{ fontSize: 12, color: PALETTE.muted, marginTop: 10, marginBottom: 0 }}>
                {mining.forecasting.notes}
              </p>
            </div>

            {/* Method D: Association Rules */}
            <div className="panel" style={{ marginBottom: 20 }}>
              <div className="panel-header">
                <div>
                  <h3 className="panel-title">Method D · Market Basket Association Rules (FP-Growth)</h3>
                  <span className="panel-caption">
                    {formatInt(activeRules.multi_item_orders)} multi-item orders · {activeRules.rules.length} top rules
                  </span>
                </div>
                <div style={{ display: 'flex', gap: 8 }}>
                  <button
                    type="button"
                    className={`tab-btn ${ruleLevel === 'category' ? 'active' : ''}`}
                    onClick={() => setRuleLevel('category')}
                  >
                    Category Level
                  </button>
                  <button
                    type="button"
                    className={`tab-btn ${ruleLevel === 'product' ? 'active' : ''}`}
                    onClick={() => setRuleLevel('product')}
                  >
                    Product Level
                  </button>
                </div>
              </div>
              <div className="table-wrap">
                <table className="ledger-table">
                  <thead>
                    <tr>
                      <th>If Basket Contains</th>
                      <th>Then Also Contains</th>
                      <th className="num">Support</th>
                      <th className="num">Confidence</th>
                      <th className="num">Lift</th>
                    </tr>
                  </thead>
                  <tbody>
                    {activeRules.rules.map((r, idx) => (
                      <tr key={idx}>
                        <td>{r.antecedents.join(' + ')}</td>
                        <td>{r.consequents.join(' + ')}</td>
                        <td className="num">{formatPct(r.support * 100)}</td>
                        <td className="num">{formatPct(r.confidence * 100)}</td>
                        <td className="num mono">{r.lift.toFixed(2)}x</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
              <p style={{ fontSize: 12, color: PALETTE.muted, marginTop: 10, marginBottom: 0 }}>
                {mining.association.notes}
              </p>
            </div>

            {/* Method B: Anomaly Detection & Source Record Evidence */}
            <div className="panel">
              <div className="panel-header">
                <h3 className="panel-title">Method B · Statistical Anomaly Evidence (Isolation Forest + IQR)</h3>
                <span className="panel-caption">
                  {formatInt(mining.anomalies.iforest_anomaly_count)} flagged ({mining.anomalies.iforest_anomaly_rate_pct}%) ·{' '}
                  {formatInt(mining.anomalies.overlap_with_iqr_multi)} match 2+ IQR flags
                </span>
              </div>
              <div className="table-wrap">
                <table className="ledger-table">
                  <thead>
                    <tr>
                      <th>Item ID</th>
                      <th>Date</th>
                      <th>Product</th>
                      <th>Market</th>
                      <th className="num">Sales</th>
                      <th className="num">Profit</th>
                      <th className="num">Delay (d)</th>
                      <th>Top Drivers</th>
                    </tr>
                  </thead>
                  <tbody>
                    {mining.anomalies.top_records.map((rec) => (
                      <tr key={rec.order_item_id}>
                        <td className="mono">#{rec.order_item_id}</td>
                        <td className="mono">{rec.order_date}</td>
                        <td>{rec.product_name}</td>
                        <td>{rec.market}</td>
                        <td className="num">{formatCurrency(rec.sales)}</td>
                        <td className="num">{formatCurrency(rec.order_profit)}</td>
                        <td className="num">{rec.shipping_delay_days}</td>
                        <td className="mono" style={{ fontSize: 11 }}>{rec.top_drivers.join(' · ')}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
              <p style={{ fontSize: 12, color: PALETTE.muted, marginTop: 10, marginBottom: 0 }}>
                {mining.anomalies.notes}
              </p>
            </div>
          </main>
        );
      })()}

      {/* ---------------- PROVENANCE ---------------- */}
      {!loading && !error && tab === 'provenance' && provenance && (
        <main className="page-section">
          <div className="section-heading">
            <h2>Data Provenance &amp; Audit Registry</h2>
            <span className="section-note">Live metadata from meta.source_registry &amp; meta.etl_runs</span>
          </div>

          {provenance.sources.map((src) => (
            <div className="panel" key={src.source_id} style={{ marginBottom: 20 }}>
              <div className="panel-header">
                <h3 className="panel-title">{src.display_name}</h3>
                <span className="tag ontime">{src.licence}</span>
              </div>
              <dl className="meta-grid">
                <div className="meta-item">
                  <dt>Source DOI / URL</dt>
                  <dd>
                    <a href={src.source_url} target="_blank" rel="noreferrer" style={{ color: PALETTE.slate }}>
                      {src.source_url}
                    </a>
                  </dd>
                </div>
                <div className="meta-item">
                  <dt>File &amp; Encoding</dt>
                  <dd className="mono">
                    {src.file_name} ({src.encoding})
                  </dd>
                </div>
                <div className="meta-item">
                  <dt>Grain</dt>
                  <dd>{src.grain_note}</dd>
                </div>
                <div className="meta-item">
                  <dt>Retrieval Date</dt>
                  <dd className="mono">{src.retrieval_date ?? '—'}</dd>
                </div>
                <div className="meta-item" style={{ gridColumn: '1 / -1' }}>
                  <dt>SHA-256 Checksum</dt>
                  <dd className="checksum">{src.sha256_checksum ?? '—'}</dd>
                </div>
                <div className="meta-item" style={{ gridColumn: '1 / -1' }}>
                  <dt>Known Limitations</dt>
                  <dd>{src.known_limits ?? 'None recorded'}</dd>
                </div>
              </dl>
            </div>
          ))}

          <div className="grid-wide-narrow">
            <div className="panel">
              <div className="panel-header">
                <h3 className="panel-title">Recent ETL Runs</h3>
                <span className="panel-caption">meta.etl_runs</span>
              </div>
              <div className="table-wrap">
                <table className="ledger-table">
                  <thead>
                    <tr>
                      <th>Run</th>
                      <th>Status</th>
                      <th>Started</th>
                      <th className="num">Read</th>
                      <th className="num">Loaded</th>
                      <th className="num">Rejected</th>
                    </tr>
                  </thead>
                  <tbody>
                    {provenance.etl_runs.map((run) => (
                      <tr key={run.run_id}>
                        <td className="mono">#{run.run_id}</td>
                        <td>
                          <span className={`tag ${run.status === 'succeeded' ? 'ontime' : 'late'}`}>
                            {run.status}
                          </span>
                        </td>
                        <td className="mono">{formatDateShort(run.started_at)}</td>
                        <td className="num">{formatInt(run.rows_read)}</td>
                        <td className="num">{formatInt(run.rows_loaded)}</td>
                        <td className="num">{formatInt(run.rows_rejected)}</td>
                      </tr>
                    ))}
                    {provenance.etl_runs.length === 0 && (
                      <tr>
                        <td colSpan={6} style={{ textAlign: 'center', padding: 20, color: PALETTE.muted }}>
                          No ETL runs recorded yet.
                        </td>
                      </tr>
                    )}
                  </tbody>
                </table>
              </div>
            </div>

            <div className="panel">
              <div className="panel-header">
                <h3 className="panel-title">Warehouse Row Counts</h3>
                <span className="panel-caption">Neon PostgreSQL</span>
              </div>
              <div className="table-wrap">
                <table className="ledger-table">
                  <thead>
                    <tr>
                      <th>Table</th>
                      <th className="num">Rows</th>
                    </tr>
                  </thead>
                  <tbody>
                    {Object.entries(provenance.warehouse_row_counts).map(([table, count]) => (
                      <tr key={table}>
                        <td className="mono">{table}</td>
                        <td className="num">{formatInt(count)}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </div>
          </div>
        </main>
      )}

      <footer className="footer">
        <span>SupplyChainIQ</span>
      </footer>
    </div>
  );
}
