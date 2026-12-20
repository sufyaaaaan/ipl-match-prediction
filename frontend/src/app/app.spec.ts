import { TestBed } from '@angular/core/testing';
import { HttpClient, provideHttpClient, withInterceptors } from '@angular/common/http';
import { HttpTestingController, provideHttpClientTesting } from '@angular/common/http/testing';
import { App } from './app';
import { authInterceptor } from './api.service';
import { AuthPanel } from './auth-panel';
import { AuthStore } from './auth.store';
import { FEATURES } from './feature-schema';
import { Predictor } from './predictor';

function configure() {
  return TestBed.configureTestingModule({
    imports: [App],
    providers: [provideHttpClient(withInterceptors([authInterceptor])), provideHttpClientTesting()],
  }).compileComponents();
}

describe('App shell', () => {
  beforeEach(async () => {
    localStorage.clear();
    await configure();
  });

  it('shows the sign-in panel while logged out', async () => {
    const fixture = TestBed.createComponent(App);
    await fixture.whenStable();
    const el = fixture.nativeElement as HTMLElement;
    expect(el.querySelector('h1')?.textContent).toContain('IPL Live Match Predictor');
    expect(el.querySelector('app-auth-panel')).toBeTruthy();
    expect(el.querySelector('app-predictor')).toBeNull();
  });

  it('shows the predictor once a token exists', async () => {
    TestBed.inject(AuthStore).set('tok', { id: 1, email: 'a@b.co', name: 'Ann' });
    const fixture = TestBed.createComponent(App);
    await fixture.whenStable();
    expect((fixture.nativeElement as HTMLElement).querySelector('app-predictor')).toBeTruthy();
  });
});

describe('Predictor', () => {
  beforeEach(async () => { await configure(); });

  it('renders one control per feature', async () => {
    const fixture = TestBed.createComponent(Predictor);
    await fixture.whenStable();
    expect((fixture.nativeElement as HTMLElement).querySelectorAll('form label').length).toBe(FEATURES.length);
  });

  it('rejects identical batting and bowling teams', () => {
    const p = TestBed.createComponent(Predictor).componentInstance;
    p.values['bowling_team'] = p.values['batting_team'];
    p.submit();
    expect(p.error()).toContain('different');
  });

  it('validates numeric ranges before calling the API', () => {
    const p = TestBed.createComponent(Predictor).componentInstance;
    p.values['wickets_lost'] = 11;
    p.submit();
    expect(p.error()).toContain('Wickets lost');
  });
});

describe('Auth', () => {
  beforeEach(async () => { localStorage.clear(); await configure(); });

  it('stores and clears the session token', () => {
    const store = TestBed.inject(AuthStore);
    store.set('abc', { id: 1, email: 'a@b.co', name: 'Ann' });
    expect(store.loggedIn()).toBe(true);
    expect(localStorage.getItem('ipl_token')).toBe('abc');
    store.clear();
    expect(store.loggedIn()).toBe(false);
  });

  it('toggles between sign in and register', async () => {
    const fixture = TestBed.createComponent(AuthPanel);
    fixture.componentInstance.toggle();
    await fixture.whenStable();
    expect((fixture.nativeElement as HTMLElement).querySelector('h2')?.textContent).toContain('Create account');
  });

  it('adds the bearer token to API requests', () => {
    TestBed.inject(AuthStore).set('secret', { id: 1, email: 'a@b.co', name: 'Ann' });
    const http = TestBed.inject(HttpClient);
    const ctrl = TestBed.inject(HttpTestingController);
    http.get('/api/auth/me').subscribe();
    const req = ctrl.expectOne('/api/auth/me');
    expect(req.request.headers.get('Authorization')).toBe('Bearer secret');
    ctrl.verify();
  });
});
