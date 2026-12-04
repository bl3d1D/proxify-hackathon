import { provideHttpClient } from '@angular/common/http';
import { HttpTestingController, provideHttpClientTesting } from '@angular/common/http/testing';
import { TestBed } from '@angular/core/testing';

import { Profile } from '../profile/profile.models';
import { AuthResponse } from './auth.models';
import { AuthService } from './auth.service';

const profile: Profile = {
  id: 4,
  display_name: 'Ada',
  weekly_minutes: 300,
  skills: [],
};

describe('AuthService', () => {
  let service: AuthService;
  let http: HttpTestingController;

  beforeEach(() => {
    localStorage.clear();
    TestBed.configureTestingModule({
      providers: [provideHttpClient(), provideHttpClientTesting()],
    });
    service = TestBed.inject(AuthService);
    http = TestBed.inject(HttpTestingController);
  });

  afterEach(() => {
    http.verify();
    localStorage.clear();
  });

  it('posts a registration and leaves the token unsaved until remember', () => {
    let body: AuthResponse | undefined;
    service
      .register({ email: 'ada@example.com', password: 'correct-horse', display_name: 'Ada' })
      .subscribe((response) => {
        body = response;
      });

    const request = http.expectOne('/api/auth/register');
    expect(request.request.method).toBe('POST');
    expect(request.request.body).toEqual({
      email: 'ada@example.com',
      password: 'correct-horse',
      display_name: 'Ada',
    });
    request.flush({
      access_token: 'signed-jwt',
      token_type: 'bearer',
      user: { id: 1, email: 'ada@example.com' },
      profile,
    });

    expect(body?.user.email).toBe('ada@example.com');
    expect(service.token()).toBeNull();
    expect(localStorage.getItem('metamorphosis.session')).toBeNull();
  });

  it('posts a login', () => {
    service.login({ email: 'ada@example.com', password: 'correct-horse' }).subscribe();

    const request = http.expectOne('/api/auth/login');
    expect(request.request.method).toBe('POST');
    expect(request.request.body).toEqual({
      email: 'ada@example.com',
      password: 'correct-horse',
    });
    request.flush({
      access_token: 'signed-jwt',
      token_type: 'bearer',
      user: { id: 1, email: 'ada@example.com' },
      profile,
    });
  });

  it('sends the remembered token on the session request', () => {
    service.remember('signed-jwt');
    service.me().subscribe();

    const request = http.expectOne('/api/auth/me');
    expect(request.request.headers.get('Authorization')).toBe('Bearer signed-jwt');
    request.flush({ user: { id: 1, email: 'ada@example.com' }, profile });
    expect(localStorage.getItem('metamorphosis.session')).toBe(
      JSON.stringify({ accessToken: 'signed-jwt' }),
    );
  });

  it('drops the token on clear', () => {
    service.remember('signed-jwt');
    service.clear();

    expect(service.token()).toBeNull();
    expect(localStorage.getItem('metamorphosis.session')).toBeNull();
  });

  it('patches the account with the stored token', () => {
    service.remember('signed-jwt');
    service.updateAccount({ display_name: 'Ada Lovelace' }).subscribe();

    const request = http.expectOne('/api/auth/me');
    expect(request.request.method).toBe('PATCH');
    expect(request.request.headers.get('Authorization')).toBe('Bearer signed-jwt');
    expect(request.request.body).toEqual({ display_name: 'Ada Lovelace' });
    request.flush({
      user: { id: 1, email: 'ada@example.com' },
      profile: { ...profile, display_name: 'Ada Lovelace' },
    });
  });

  it('reads a saved session when the service is created', () => {
    localStorage.setItem('metamorphosis.session', JSON.stringify({ accessToken: 'saved-jwt' }));
    TestBed.resetTestingModule();
    TestBed.configureTestingModule({
      providers: [provideHttpClient(), provideHttpClientTesting()],
    });

    expect(TestBed.inject(AuthService).token()).toBe('saved-jwt');
  });
});
