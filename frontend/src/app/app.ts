import { Component, OnInit, inject, signal } from '@angular/core';
import { ApiService, HealthResponse, Scenario } from './api.service';
import { AuthStore } from './auth.store';
import { AuthPanel } from './auth-panel';
import { Catalog } from './catalog';
import { History } from './history';
import { Predictor } from './predictor';

type Tab = 'predict' | 'catalog' | 'history';

@Component({
  selector: 'app-root',
  imports: [AuthPanel, Catalog, History, Predictor],
  templateUrl: './app.html',
  styleUrl: './app.css',
})
export class App implements OnInit {
  /** GitHub Pages serves only static files, so the live API is unavailable there. */
  readonly deployedStatic = window.location.hostname.endsWith('github.io');
  readonly auth = inject(AuthStore);
  private api = inject(ApiService);

  readonly tab = signal<Tab>('predict');
  readonly health = signal<HealthResponse | null>(null);
  readonly backendDown = signal(false);
  readonly scenario = signal<Scenario | null>(null);

  ngOnInit() {
    if (this.deployedStatic) return;
    this.api.health().subscribe({
      next: (h) => this.health.set(h),
      error: () => this.backendDown.set(true),
    });
    if (this.auth.token()) {
      this.api.me().subscribe({
        next: (r) => this.auth.user.set(r.user),
        error: () => this.auth.clear(),
      });
    }
  }

  show(tab: Tab) { this.tab.set(tab); }

  usePredictor(s: Scenario) {
    this.scenario.set(s);
    this.tab.set('predict');
  }

  logout() {
    this.api.logout().subscribe({ complete: () => this.auth.clear(), error: () => this.auth.clear() });
  }
}
