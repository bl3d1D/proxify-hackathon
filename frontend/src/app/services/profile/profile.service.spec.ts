import { provideHttpClient } from '@angular/common/http';
import { HttpTestingController, provideHttpClientTesting } from '@angular/common/http/testing';
import { TestBed } from '@angular/core/testing';

import { AuthService } from '../auth/auth.service';
import { Profile } from './profile.models';
import { ProfileService } from './profile.service';

const profile: Profile = {
  id: 4,
  display_name: 'Ada',
  weekly_minutes: 300,
  skills: [],
};

describe('ProfileService', () => {
  let service: ProfileService;
  let auth: AuthService;
  let http: HttpTestingController;

  beforeEach(() => {
    localStorage.clear();
    TestBed.configureTestingModule({
      providers: [provideHttpClient(), provideHttpClientTesting()],
    });
    service = TestBed.inject(ProfileService);
    auth = TestBed.inject(AuthService);
    http = TestBed.inject(HttpTestingController);
  });

  afterEach(() => {
    http.verify();
    localStorage.clear();
  });

  it('loads the catalog without a login token', () => {
    service.skills().subscribe();
    const skills = http.expectOne('/api/skills');
    expect(skills.request.headers.has('Authorization')).toBe(false);
    skills.flush([{ id: 430, name: 'FastAPI', parent_id: 75 }]);
  });

  it('sends the account token when updating a profile', () => {
    auth.remember('signed-jwt');
    service.updateProfile(4, { display_name: 'Ada', weekly_minutes: 120 }).subscribe();

    const update = http.expectOne(
      (request) => request.url === '/api/profiles/4' && request.method === 'PATCH',
    );
    expect(update.request.headers.get('Authorization')).toBe('Bearer signed-jwt');
    expect(update.request.body).toEqual({ display_name: 'Ada', weekly_minutes: 120 });
    update.flush({ ...profile, weekly_minutes: 120 });
  });
});