import { Component, inject, signal } from '@angular/core';
import { FormsModule } from '@angular/forms';
import { ApiService } from './api.service';
import { AuthStore } from './auth.store';

@Component({
  selector: 'app-auth-panel',
  imports: [FormsModule],
  template: `
    <section class="card auth">
      <h2>{{ mode() === 'login' ? 'Sign in' : 'Create account' }}</h2>
      <form (ngSubmit)="submit()">
        @if (mode() === 'register') {
          <label>Name <input name="name" [(ngModel)]="name" required maxlength="80" autocomplete="name" /></label>
        }
        <label>Email <input name="email" type="email" [(ngModel)]="email" required autocomplete="email" /></label>
        <label>Password <input name="password" type="password" [(ngModel)]="password" required minlength="8"
                autocomplete="current-password" /></label>
        <div class="actions">
          <button type="submit" [disabled]="busy()">{{ mode() === 'login' ? 'Sign in' : 'Register' }}</button>
          <button type="button" class="secondary" (click)="toggle()">
            {{ mode() === 'login' ? 'Need an account?' : 'Have an account?' }}
          </button>
        </div>
      </form>
      @if (message()) { <p [class]="isError() ? 'error' : 'ok'" role="alert">{{ message() }}</p> }
    </section>
  `,
})
export class AuthPanel {
  private api = inject(ApiService);
  private store = inject(AuthStore);

  readonly mode = signal<'login' | 'register'>('login');
  readonly busy = signal(false);
  readonly message = signal('');
  readonly isError = signal(false);
  name = '';
  email = '';
  password = '';

  toggle() {
    this.mode.update((m) => (m === 'login' ? 'register' : 'login'));
    this.message.set('');
  }

  submit() {
    this.busy.set(true);
    this.message.set('');
    if (this.mode() === 'register') {
      this.api.register(this.name, this.email, this.password).subscribe({
        next: () => {
          this.busy.set(false);
          this.mode.set('login');
          this.isError.set(false);
          this.message.set('Account created. Sign in to continue.');
        },
        error: (e) => this.fail(e),
      });
      return;
    }
    this.api.login(this.email, this.password).subscribe({
      next: (r) => { this.store.set(r.token, r.user); this.busy.set(false); },
      error: (e) => this.fail(e),
    });
  }

  private fail(err: { error?: { error?: string; details?: string[] }; message: string }) {
    this.busy.set(false);
    this.isError.set(true);
    this.message.set(err.error?.details?.join('; ') || err.error?.error || err.message);
  }
}
