import { CommonModule, CurrencyPipe } from '@angular/common';
import { ChangeDetectionStrategy, Component, computed, inject, signal } from '@angular/core';
import { ActivatedRoute } from '@angular/router';

import {
  assets,
  movers,
  portfolioHistory,
  snapshots,
  watchlist,
  widgets,
  workspaceDescriptions,
} from './workspace.data';
import { AssetRecord, WorkspaceMode, WorkspaceWidget } from './workspace.model';

@Component({
  selector: 'app-workspace-page',
  imports: [CommonModule, CurrencyPipe],
  templateUrl: './workspace-page.component.html',
  styleUrl: './workspace-page.component.css',
  changeDetection: ChangeDetectionStrategy.OnPush,
})
export class WorkspacePageComponent {
  private readonly route = inject(ActivatedRoute);

  readonly searchTerm = signal('');
  readonly widgetState = signal<Record<string, boolean>>(
    Object.fromEntries(widgets.map((widget) => [widget.id, true])),
  );

  readonly mode = computed<WorkspaceMode>(
    () => (this.route.snapshot.data['mode'] as WorkspaceMode | undefined) ?? 'portfolio',
  );

  readonly description = computed(() => workspaceDescriptions[this.mode()]);
  readonly visibleWidgets = computed(() =>
    widgets.filter(
      (widget) => widget.workspaceModes.includes(this.mode()) && this.widgetState()[widget.id] !== false,
    ),
  );

  readonly summary = computed(() => ({
    openPositions: assets.length,
    marketValue: assets.reduce((sum, asset) => sum + asset.currentPrice * asset.units, 0),
    invested: assets.reduce((sum, asset) => sum + asset.invested, 0),
    unrealizedPnl: assets.reduce((sum, asset) => sum + asset.pnl, 0),
    activeWatchlist: watchlist.length,
  }));

  readonly filteredAssets = computed(() => {
    const term = this.searchTerm().trim().toLowerCase();
    if (!term) {
      return assets;
    }
    return assets.filter(
      (asset) =>
        asset.symbol.toLowerCase().includes(term) ||
        asset.name.toLowerCase().includes(term) ||
        asset.assetClass.toLowerCase().includes(term),
    );
  });

  readonly filteredWatchlist = computed(() => {
    const term = this.searchTerm().trim().toLowerCase();
    if (!term) {
      return watchlist;
    }
    return watchlist.filter(
      (item) => item.symbol.toLowerCase().includes(term) || item.thesis.toLowerCase().includes(term),
    );
  });

  readonly filteredMovers = computed(() => {
    const term = this.searchTerm().trim().toLowerCase();
    if (!term) {
      return movers;
    }
    return movers.filter((item) => item.symbol.toLowerCase().includes(term));
  });

  trackWidget(_: number, widget: WorkspaceWidget): string {
    return widget.id;
  }

  trackAsset(_: number, asset: AssetRecord): string {
    return asset.id;
  }

  toggleWidget(widgetId: string): void {
    this.widgetState.update((current) => ({ ...current, [widgetId]: !current[widgetId] }));
  }

  setSearchTerm(value: string): void {
    this.searchTerm.set(value);
  }

  buildLinePath(values: readonly number[], width = 1000, height = 120, pad = 8): string {
    if (!values.length) {
      return '';
    }
    const min = Math.min(...values);
    const max = Math.max(...values);
    const span = max - min || 1;
    return values
      .map((value, index) => {
        const x = pad + index * ((width - pad * 2) / Math.max(values.length - 1, 1));
        const y = height - pad - ((value - min) / span) * (height - pad * 2);
        return `${index === 0 ? 'M' : 'L'} ${x.toFixed(2)} ${y.toFixed(2)}`;
      })
      .join(' ');
  }

  buildAreaPath(values: readonly number[], width = 1000, height = 120, pad = 8): string {
    const linePath = this.buildLinePath(values, width, height, pad);
    if (!linePath) {
      return '';
    }
    return `${linePath} L ${width - pad} ${height - pad} L ${pad} ${height - pad} Z`;
  }

  assetSparkPath(asset: AssetRecord): string {
    return this.buildLinePath(asset.history.map((point) => point.price));
  }

  sparkPath(values: readonly number[]): string {
    return this.buildLinePath(values, 100, 36, 3);
  }

  readonly marketValuePath = computed(() =>
    this.buildLinePath(portfolioHistory.map((point) => point.marketValue), 1000, 220, 20),
  );

  readonly marketValueAreaPath = computed(() =>
    this.buildAreaPath(portfolioHistory.map((point) => point.marketValue), 1000, 220, 20),
  );

  readonly pnlPath = computed(() =>
    this.buildLinePath(portfolioHistory.map((point) => point.pnl), 1000, 220, 20),
  );

  readonly pnlAreaPath = computed(() =>
    this.buildAreaPath(portfolioHistory.map((point) => point.pnl), 1000, 220, 20),
  );

  readonly portfolioHistory = portfolioHistory;
  readonly assets = assets;
  readonly watchlist = watchlist;
  readonly movers = movers;
  readonly snapshots = snapshots;
  readonly widgets = widgets;
}
