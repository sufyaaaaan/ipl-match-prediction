import { TestBed } from '@angular/core/testing';
import { provideHttpClient } from '@angular/common/http';
import { provideHttpClientTesting } from '@angular/common/http/testing';
import { App } from './app';
import { FEATURES } from './feature-schema';

describe('App', () => {
  beforeEach(async () => {
    await TestBed.configureTestingModule({
      imports: [App],
      providers: [provideHttpClient(), provideHttpClientTesting()],
    }).compileComponents();
  });

  it('should create the app', () => {
    const fixture = TestBed.createComponent(App);
    expect(fixture.componentInstance).toBeTruthy();
  });

  it('renders the title and one control per feature', async () => {
    const fixture = TestBed.createComponent(App);
    await fixture.whenStable();
    const el = fixture.nativeElement as HTMLElement;
    expect(el.querySelector('h1')?.textContent).toContain('IPL Live Match Predictor');
    expect(el.querySelectorAll('form label').length).toBe(FEATURES.length);
  });

  it('rejects identical batting and bowling teams', async () => {
    const fixture = TestBed.createComponent(App);
    const app = fixture.componentInstance;
    app.values['bowling_team'] = app.values['batting_team'];
    app.submit();
    expect(app.error()).toContain('different');
  });
});
