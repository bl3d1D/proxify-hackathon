import { provideHttpClient } from '@angular/common/http';
import { HttpTestingController, provideHttpClientTesting } from '@angular/common/http/testing';
import { TestBed } from '@angular/core/testing';
import { provideRouter } from '@angular/router';

import { AuthService } from '../auth/auth.service';
import { SessionService } from './session.service';

describe('SessionService', () => {
  let session: SessionService;
  let auth: AuthService;
  let http: HttpTestingController;

  beforeEach(() => {
    localStorage.clear();
    TestBed.configureTestingModule({
      providers: [provideHttpClient(), provideHttpClientTesting(), provideRouter([])],
    });
    session = TestBed.inject(SessionService);
    auth = TestBed.inject(AuthService);
    http = TestBed.inject(HttpTestingController);
  });

  afterEach(() => {
    http.verify();
    localStorage.clear();
  });

  it('opens the catalog and the saved account', async () => {
    auth.remember('signed-jwt');
    const pending = session.open();
    http.expectOne('/api/skills').flush([{ id: 75, name: 'Python', parent_id: null }]);
    http.expectOne('/api/auth/me').flush({
      user: { id: 1, email: 'ada@example.com' },
      profile: { id: 4, display_name: 'Ada', weekly_minutes: 300, skills: [] },
    });
    await pending;
    expect(session.catalog()).toHaveLength(1);
    expect(session.profile()?.display_name).toBe('Ada');
  });

  it('signs out when the saved token is rejected', async () => {
    auth.remember('expired-jwt');
    const pending = session.open();
    http.expectOne('/api/skills').flush([]);
    http.expectOne('/api/auth/me').flush('Invalid token', { status: 401, statusText: 'Unauthorized' });
    await pending;
    expect(session.profile()).toBeNull();
    expect(auth.token()).toBeNull();
  });
});