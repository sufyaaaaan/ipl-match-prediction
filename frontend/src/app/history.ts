import { Component, OnInit, inject, signal } from '@angular/core';
import { ApiService, SavedPrediction } from './api.service';

@Component({
  selector: 'app-history',
  template: `
    <section class="card">
      <h2>My predictions</h2>
      @if (error()) { <p class="error" role="alert">{{ error() }}</p> }
      @if (items().length === 0 && !error()) { <p class="muted">No predictions yet. Make one on the Predict tab.</p> }
      <table>
        @if (items().length > 0) {
          <thead><tr><th>#</th><th>When (UTC)</th><th>Batting</th><th>Score</th><th>Win prob.</th><th>Result</th></tr></thead>
        }
        <tbody>
          @for (p of items(); track p.id) {
            <tr>
              <td>{{ p.id }}</td><td>{{ p.created_at.slice(0, 19).replace('T', ' ') }}</td>
              <td>{{ p.input['batting_team'] }}</td><td>{{ p.input['current_score'] }}/{{ p.input['wickets_lost'] }}</td>
              <td>{{ (p.win_probability * 100).toFixed(1) }}%</td><td>{{ p.label }}</td>
            </tr>
          }
        </tbody>
      </table>
    </section>
  `,
})
export class History implements OnInit {
  private api = inject(ApiService);
  readonly items = signal<SavedPrediction[]>([]);
  readonly error = signal('');

  ngOnInit() {
    this.api.predictions().subscribe({
      next: (r) => this.items.set(r.items),
      error: (e) => this.error.set(`Could not load history (${e.status || 'network'})`),
    });
  }
}
