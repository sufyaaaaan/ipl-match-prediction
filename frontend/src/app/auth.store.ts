import { Injectable, computed, signal } from '@angular/core';

const KEY = 'ipl_token';

function readToken(): string | null {
  try { return localStorage.getItem(KEY); } catch { return null; }
}

/** Holds the session token and signed-in user (kept in localStorage when available). */
@Injectable({ providedIn: 'root' })
export class AuthStore {
  readonly token = signal<string | null>(readToken());
  readonly user = signal<{ id: number; email: string; name: string } | null>(null);
  readonly loggedIn = computed(() => this.token() !== null);

  set(token: string, user: { id: number; email: string; name: string }) {
    this.token.set(token);
    this.user.set(user);
    try { localStorage.setItem(KEY, token); } catch { /* storage unavailable */ }
  }

  clear() {
    this.token.set(null);
    this.user.set(null);
    try { localStorage.removeItem(KEY); } catch { /* storage unavailable */ }
  }
}
