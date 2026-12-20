import { Component, effect, inject, input, signal } from '@angular/core';
import { FormsModule } from '@angular/forms';
import { FEATURES, Feature } from './feature-schema';
import { ApiService, PredictionResponse, Scenario } from './api.service';

@Component({
  selector: 'app-predictor',
  imports: [FormsModule],
  templateUrl: './predictor.html',
})
export class Predictor {
  readonly fields: Feature[] = FEATURES;
  /** GitHub Pages serves static files only, so predictions are disabled there. */
  readonly deployedStatic = window.location.hostname.endsWith('github.io');
  /** A catalog scenario to load into the form (and to compare with the real outcome). */
  readonly scenario = input<Scenario | null>(null);

  values: Record<string, string | number | null> = {};
  readonly loading = signal(false);
  readonly error = signal('');
  readonly result = signal<PredictionResponse | null>(null);
  private scenarioId: number | null = null;

  private api = inject(ApiService);

  constructor() {
    this.loadExample();
    effect(() => {
      const s = this.scenario();
      if (s) {
        this.values = { ...s.input, batter_recent_run_average: null, bowler_recent_wicket_rate: null };
        this.scenarioId = s.id;
        this.result.set(null);
        this.error.set('');
      }
    });
  }

  loadExample() {
    this.scenarioId = null;
    this.values = {
      season_year: 2025, venue: 'Eden Gardens, Kolkata',
      batting_team: 'Kolkata Knight Riders', bowling_team: 'Royal Challengers Bengaluru',
      toss_winner: 'Royal Challengers Bengaluru', toss_decision: 'field',
      over: 12, ball_in_over: 3, current_score: 98, wickets_lost: 3,
      last_5_runs: 9, last_5_wickets: 0,
      batter_recent_run_average: null, bowler_recent_wicket_rate: null,
    };
    this.result.set(null);
    this.error.set('');
  }

  submit() {
    this.error.set('');
    this.result.set(null);
    if (this.deployedStatic) {
      this.error.set('Static GitHub Pages demo: run the Docker Compose stack for live predictions.');
      return;
    }
    const payload: Record<string, string | number> = {};
    for (const f of this.fields) {
      const v = this.values[f.name];
      const empty = v === null || v === undefined || v === '';
      if (empty) {
        if (f.required === false) continue;
        this.error.set(`Enter a value for "${f.label}"`);
        return;
      }
      if (f.kind === 'number') {
        const n = Number(v);
        if (!Number.isFinite(n)) { this.error.set(`Invalid number for "${f.label}"`); return; }
        if ((f.min !== undefined && n < f.min) || (f.max !== undefined && n > f.max)) {
          this.error.set(`"${f.label}" must be between ${f.min} and ${f.max}`);
          return;
        }
        payload[f.name] = n;
      } else {
        payload[f.name] = String(v);
      }
    }
    if (payload['batting_team'] === payload['bowling_team']) {
      this.error.set('Batting and bowling teams must be different.');
      return;
    }
    if (this.scenarioId !== null) payload['scenario_id'] = this.scenarioId;
    this.loading.set(true);
    this.api.predict(payload).subscribe({
      next: (r) => { this.result.set(r); this.loading.set(false); },
      error: (err) => {
        const detail = err.error?.details?.join('; ') || err.error?.error || err.message;
        this.error.set(`API error ${err.status || ''}: ${detail}`);
        this.loading.set(false);
      },
    });
  }

  pct(x: number): string {
    return (x * 100).toFixed(1) + '%';
  }
}
