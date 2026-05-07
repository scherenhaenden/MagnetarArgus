export type WorkspaceMode = 'portfolio' | 'discover';

export type WidgetKind =
  | 'hero'
  | 'summary'
  | 'curve'
  | 'positions'
  | 'watchlist'
  | 'allocation'
  | 'movers'
  | 'snapshots'
  | 'search'
  | 'insight';

export interface AssetPoint {
  readonly date: string;
  readonly price: number;
  readonly pnl: number;
}

export interface AssetRecord {
  readonly id: string;
  readonly symbol: string;
  readonly name: string;
  readonly assetClass: string;
  readonly currentPrice: number;
  readonly invested: number;
  readonly units: number;
  readonly pnl: number;
  readonly allocation: number;
  readonly history: AssetPoint[];
}

export interface WatchlistRecord {
  readonly symbol: string;
  readonly target: number;
  readonly current: number;
  readonly thesis: string;
  readonly trend: number[];
}

export interface MoverRecord {
  readonly symbol: string;
  readonly move: string;
  readonly change: string;
  readonly tone: 'up' | 'down';
}

export interface SnapshotRecord {
  readonly capturedAt: string;
  readonly totalEquity: string;
  readonly unrealized: string;
  readonly availableMargin: string;
}

export interface WorkspaceWidget {
  readonly id: string;
  readonly kind: WidgetKind;
  readonly title: string;
  readonly description: string;
  readonly workspaceModes: readonly WorkspaceMode[];
  readonly gridClass: string;
}
