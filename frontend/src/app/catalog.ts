import { Component, OnInit, inject, output, signal } from '@angular/core';
import { FormsModule } from '@angular/forms';
import { ApiService, Scenario } from './api.service';

@Component({
  selector: 'app-catalog',
  imports: [FormsModule],
  template: `
    <section class="card">
      <h2>Match scenario catalog</h2>
      <p class="muted">Real ball-by-ball states sampled from the research dataset ({{ total() }} records).</p>
      <div class="filters">
        <label>Outcome
          <select [(ngModel)]="outcome" name="outcome" (ngModelChange)="reload()">
            <option value="">All</option>
            <option value="1">Batting team won</option>
            <option value="0">Batting team lost</option>
          </select>
        </label>
      </div>
      @if (error()) { <p class="error" role="alert">{{ error() }}</p> }
      <table>
        <thead><tr><th>#</th><th>Season</th><th>Batting</th><th>vs</th><th>Over</th><th>Score</th><th>Actual</th><th></th></tr></thead>
        <tbody>
          @for (s of items(); track s.id) {
            <tr>
              <td>{{ s.id }}</td><td>{{ s.season_year }}</td><td>{{ s.batting_team }}</td><td>{{ s.bowling_team }}</td>
              <td>{{ s.over }}.{{ s.ball_in_over }}</td><td>{{ s.current_score }}/{{ s.wickets_lost }}</td>
              <td>{{ s.actual_outcome ? 'Won' : 'Lost' }}</td>
              <td><button class="secondary small" (click)="view(s.id)">Details</button></td>
            </tr>
          }
        </tbody>
      </table>
      <div class="actions">
        <button class="secondary small" (click)="go(-1)" [disabled]="page() <= 1">Previous</button>
        <span class="muted">Page {{ page() }} of {{ pages() }}</span>
        <button class="secondary small" (click)="go(1)" [disabled]="page() >= pages()">Next</button>
      </div>
    </section>
    @if (selected(); as s) {
      <section class="card detail" aria-live="polite">
        <h3>Scenario {{ s.id }} · {{ s.venue }} ({{ s.season_year }})</h3>
        <p>
          {{ s.batting_team }} {{ s.current_score }}/{{ s.wickets_lost }} after {{ s.over }}.{{ s.ball_in_over }} overs,
          bowling side {{ s.bowling_team }}. Toss: {{ s.toss_winner }} chose to {{ s.toss_decision }}.
          Last 5 balls: {{ s.last_5_runs }} runs, {{ s.last_5_wickets }} wickets.
        </p>
        <p>Actual result: <strong>{{ s.actual_outcome ? 'batting team won' : 'batting team lost' }}</strong></p>
        <button (click)="predictRequested.emit(s)">Predict this scenario</button>
      </section>
    }
  `,
})
export class Catalog implements OnInit {
  private api = inject(ApiService);
  readonly predictRequested = output<Scenario>();

  readonly items = signal<Scenario[]>([]);
  readonly total = signal(0);
  readonly page = signal(1);
  readonly pages = signal(1);
  readonly selected = signal<Scenario | null>(null);
  readonly error = signal('');
  outcome = '';

  ngOnInit() { this.load(); }

  reload() { this.page.set(1); this.load(); }
  go(delta: number) { this.page.update((p) => p + delta); this.load(); }

  private load() {
    this.api.matches(this.page(), { outcome: this.outcome }).subscribe({
      next: (r) => {
        this.items.set(r.items);
        this.total.set(r.total);
        this.pages.set(Math.max(1, Math.ceil(r.total / r.per_page)));
        this.error.set('');
      },
      error: (e) => this.error.set(`Could not load the catalog (${e.status || 'network'})`),
    });
  }

  view(id: number) {
    this.api.match(id).subscribe({ next: (s) => this.selected.set(s) });
  }
}
