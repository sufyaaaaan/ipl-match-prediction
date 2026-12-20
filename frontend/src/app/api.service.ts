import { Injectable, inject } from '@angular/core';
import { HttpClient, HttpInterceptorFn } from '@angular/common/http';
import { Observable } from 'rxjs';
import { AuthStore } from './auth.store';

export interface User { id: number; email: string; name: string; }
export interface LoginResponse { token: string; expires_in: number; user: User; }

export interface PredictionResponse {
  id?: number | null;
  prediction: number;
  label: string;
  win_probability: number;
  lose_probability: number;
  model: string;
  derived?: Record<string, string | number>;
  disclaimer?: string;
  scenario_actual_outcome?: number | null;
}

export interface Scenario {
  id: number;
  actual_outcome: number;
  season_year: number;
  venue: string;
  batting_team: string;
  bowling_team: string;
  over: number;
  ball_in_over: number;
  current_score: number;
  wickets_lost: number;
  toss_winner: string;
  toss_decision: string;
  last_5_runs: number;
  last_5_wickets: number;
  input: Record<string, string | number>;
}

export interface Page<T> { items: T[]; total: number; page: number; per_page: number; }

export interface SavedPrediction {
  id: number;
  scenario_id: number | null;
  input: Record<string, string | number>;
  win_probability: number;
  prediction: number;
  label: string;
  model: string;
  created_at: string;
}

export interface HealthResponse { status: string; service: string; catalog_records: number; }

/** Attaches the bearer token to every API request when signed in. */
export const authInterceptor: HttpInterceptorFn = (req, next) => {
  const token = inject(AuthStore).token();
  return next(token ? req.clone({ setHeaders: { Authorization: `Bearer ${token}` } }) : req);
};

@Injectable({ providedIn: 'root' })
export class ApiService {
  private http = inject(HttpClient);

  health(): Observable<HealthResponse> { return this.http.get<HealthResponse>('/api/health'); }

  register(name: string, email: string, password: string) {
    return this.http.post<{ user: User }>('/api/auth/register', { name, email, password });
  }
  login(email: string, password: string) {
    return this.http.post<LoginResponse>('/api/auth/login', { email, password });
  }
  me() { return this.http.get<{ user: User }>('/api/auth/me'); }
  logout() { return this.http.post('/api/auth/logout', {}); }

  matches(page: number, filters: { team?: string; outcome?: string }) {
    const params: Record<string, string> = { page: String(page), per_page: '10' };
    if (filters.team) params['team'] = filters.team;
    if (filters.outcome) params['outcome'] = filters.outcome;
    return this.http.get<Page<Scenario>>('/api/matches', { params });
  }
  match(id: number) { return this.http.get<Scenario>(`/api/matches/${id}`); }

  predict(payload: Record<string, string | number>): Observable<PredictionResponse> {
    return this.http.post<PredictionResponse>('/api/predict', payload);
  }
  predictions() { return this.http.get<{ items: SavedPrediction[] }>('/api/predictions'); }
}
