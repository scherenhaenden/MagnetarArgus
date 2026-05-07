import {
  AssetRecord,
  MoverRecord,
  SnapshotRecord,
  WatchlistRecord,
  WorkspaceMode,
  WorkspaceWidget,
} from './workspace.model';

export const workspaceDescriptions: Record<WorkspaceMode, { heading: string; subheading: string; note: string }> = {
  portfolio: {
    heading: 'Personal portfolio cockpit',
    subheading: 'A focused view for your own positions, risk, snapshots, and portfolio shape.',
    note: 'This mode follows the intent behind design-one: less market noise, more ownership context.',
  },
  discover: {
    heading: 'Discovery and research workspace',
    subheading: 'A broader surface for searching instruments, comparing movers, and testing watchlist ideas.',
    note: 'This mode follows the intent behind design-2 and the PNG: discovery is a separate mode, not your default cockpit.',
  },
};

export const widgets: readonly WorkspaceWidget[] = [
  {
    id: 'hero',
    kind: 'hero',
    title: 'Workspace overview',
    description: 'Explains the active mode and why it exists.',
    workspaceModes: ['portfolio', 'discover'],
    gridClass: 'span-12',
  },
  {
    id: 'summary',
    kind: 'summary',
    title: 'Key metrics',
    description: 'Immediate portfolio and account numbers.',
    workspaceModes: ['portfolio', 'discover'],
    gridClass: 'span-12',
  },
  {
    id: 'curve',
    kind: 'curve',
    title: 'Portfolio performance',
    description: 'Main curve for market value and unrealized PnL.',
    workspaceModes: ['portfolio', 'discover'],
    gridClass: 'span-8',
  },
  {
    id: 'allocation',
    kind: 'allocation',
    title: 'Allocation mix',
    description: 'Quick view of exposure by asset.',
    workspaceModes: ['portfolio', 'discover'],
    gridClass: 'span-4',
  },
  {
    id: 'positions',
    kind: 'positions',
    title: 'Owned positions',
    description: 'Your own holdings, not the whole market.',
    workspaceModes: ['portfolio'],
    gridClass: 'span-8',
  },
  {
    id: 'watchlist',
    kind: 'watchlist',
    title: 'Watchlist highlights',
    description: 'The next things you might want to buy.',
    workspaceModes: ['portfolio', 'discover'],
    gridClass: 'span-4',
  },
  {
    id: 'snapshots',
    kind: 'snapshots',
    title: 'Recent account snapshots',
    description: 'Point-in-time health markers.',
    workspaceModes: ['portfolio'],
    gridClass: 'span-12',
  },
  {
    id: 'search',
    kind: 'search',
    title: 'Instrument search board',
    description: 'Discovery mode starts with search and comparison.',
    workspaceModes: ['discover'],
    gridClass: 'span-8',
  },
  {
    id: 'movers',
    kind: 'movers',
    title: 'Top movers',
    description: 'Fast scan of what is moving right now.',
    workspaceModes: ['discover'],
    gridClass: 'span-4',
  },
  {
    id: 'insight',
    kind: 'insight',
    title: 'Widget strategy',
    description: 'Explains plug/unplug composition for future widgets.',
    workspaceModes: ['portfolio', 'discover'],
    gridClass: 'span-12',
  },
];

export const portfolioHistory = [
  { date: 'Apr 29', marketValue: 61200, pnl: 6200 },
  { date: 'May 02', marketValue: 80400, pnl: 11800 },
  { date: 'May 06', marketValue: 87250, pnl: 13560 },
  { date: 'May 11', marketValue: 93300, pnl: 14920 },
  { date: 'May 17', marketValue: 98732, pnl: 15642 },
  { date: 'May 23', marketValue: 91420, pnl: 12114 },
  { date: 'May 29', marketValue: 100840, pnl: 16411 },
] as const;

export const assets: readonly AssetRecord[] = [
  {
    id: 'nvda',
    symbol: 'NVDA',
    name: 'NVIDIA',
    assetClass: 'Equity',
    currentPrice: 910,
    invested: 3200,
    units: 4,
    pnl: 440,
    allocation: 28,
    history: [
      { date: '05-01', price: 840, pnl: 160 },
      { date: '05-02', price: 870, pnl: 280 },
      { date: '05-03', price: 895, pnl: 380 },
      { date: '05-04', price: 910, pnl: 440 },
    ],
  },
  {
    id: 'btc',
    symbol: 'BTC',
    name: 'Bitcoin',
    assetClass: 'Crypto',
    currentPrice: 64200,
    invested: 8700,
    units: 0.15,
    pnl: 930,
    allocation: 44,
    history: [
      { date: '05-01', price: 59000, pnl: 150 },
      { date: '05-02', price: 60500, pnl: 375 },
      { date: '05-03', price: 63100, pnl: 765 },
      { date: '05-04', price: 64200, pnl: 930 },
    ],
  },
  {
    id: 'msft',
    symbol: 'MSFT',
    name: 'Microsoft',
    assetClass: 'Equity',
    currentPrice: 428,
    invested: 4700,
    units: 12,
    pnl: 436,
    allocation: 28,
    history: [
      { date: '05-01', price: 398, pnl: -24 },
      { date: '05-02', price: 404, pnl: 48 },
      { date: '05-03', price: 417, pnl: 204 },
      { date: '05-04', price: 428, pnl: 436 },
    ],
  },
] as const;

export const watchlist: readonly WatchlistRecord[] = [
  {
    symbol: 'MSFT',
    target: 490,
    current: 463.11,
    thesis: 'AI leadership, cloud strength, watch for calmer entry.',
    trend: [12, 16, 22, 28, 32, 44, 51],
  },
  {
    symbol: 'SOL',
    target: 200,
    current: 173.32,
    thesis: 'High-throughput L1 with volatile sentiment window.',
    trend: [48, 45, 44, 39, 42, 40, 37],
  },
  {
    symbol: 'TSLA',
    target: 290,
    current: 238.77,
    thesis: 'Energy plus AI narrative, but only if trend structure improves.',
    trend: [18, 22, 20, 27, 31, 33, 29],
  },
] as const;

export const movers: readonly MoverRecord[] = [
  { symbol: 'NVDA', move: '+$4.21', change: '+4.81%', tone: 'up' },
  { symbol: 'BTC', move: '+$1,245.32', change: '+3.35%', tone: 'up' },
  { symbol: 'ETH', move: '-$23.45', change: '-1.12%', tone: 'down' },
  { symbol: 'SPY', move: '+$1.02', change: '+0.78%', tone: 'up' },
] as const;

export const snapshots: readonly SnapshotRecord[] = [
  {
    capturedAt: 'May 29, 2026 10:32',
    totalEquity: '$125,842.38',
    unrealized: '$15,642.21',
    availableMargin: '$27,110.22',
  },
  {
    capturedAt: 'May 29, 2026 09:32',
    totalEquity: '$123,441.07',
    unrealized: '$14,102.88',
    availableMargin: '$26,881.11',
  },
] as const;
