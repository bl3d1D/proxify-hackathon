import { provideHttpClient } from '@angular/common/http';
import { HttpTestingController, provideHttpClientTesting } from '@angular/common/http/testing';
import { TestBed } from '@angular/core/testing';
import { provideRouter } from '@angular/router';

import { AuthService } from '../auth/auth.service';
import { Profile } from '../profile/profile.models';
import { SessionService } from './session.service';

const profile: Profile = {
  id: 4,
  display_name: 'Ada',
  weekly_minutes: 300,
  skills: [],
};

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
    http.expectOne('/api/skill-presets').flush([]);
    http.expectOne('/api/auth/me').flush({
      user: { id: 1, email: 'ada@example.com' },
      profile,
    });
    await pending;

    expect(session.user()?.email).toBe('ada@example.com');
    expect(session.profile()?.display_name).toBe('Ada');
    expect(session.catalog()).toHaveLength(1);
  });

  it('clears the account on logout', () => {
    auth.remember('signed-jwt');
    session.adopt(
      {
        access_token: 'signed-jwt',
        token_type: 'bearer',
        user: { id: 1, email: 'ada@example.com' },
        profile,
      },
      'Signed in.',
    );

    session.logout();

    expect(session.profile()).toBeNull();
    expect(auth.token()).toBeNull();
    expect(session.accountMode()).toBe('login');
  });
});