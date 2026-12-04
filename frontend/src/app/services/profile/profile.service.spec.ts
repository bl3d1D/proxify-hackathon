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
    auth.remember('signed-jwt');
    service.skills().subscribe();
    service.presets().subscribe();

    const skills = http.expectOne('/api/skills');
    const presets = http.expectOne('/api/skill-presets');
    expect(skills.request.headers.has('Authorization')).toBe(false);
    expect(presets.request.headers.has('Authorization')).toBe(false);
    skills.flush([{ id: 430, name: 'FastAPI', parent_id: 75 }]);
    presets.flush([{ id: 'python-api', name: 'Python API', description: 'API', skill_ids: [75] }]);
  });

  it('sends the account token when reading and updating a profile', () => {
    auth.remember('signed-jwt');
    service.getProfile(4).subscribe();
    service.updateProfile(4, { display_name: 'Ada', weekly_minutes: 120 }).subscribe();

    const read = http.expectOne(
      (request) => request.url === '/api/profiles/4' && request.method === 'GET',
    );
    const update = http.expectOne(
      (request) => request.url === '/api/profiles/4' && request.method === 'PATCH',
    );
    expect(read.request.method).toBe('GET');
    expect(read.request.headers.get('Authorization')).toBe('Bearer signed-jwt');
    expect(update.request.method).toBe('PATCH');
    expect(update.request.body).toEqual({ display_name: 'Ada', weekly_minutes: 120 });
    read.flush(profile);
    update.flush({ ...profile, weekly_minutes: 120 });
  });

  it('adds, updates, and removes a skill with the account token', () => {
    auth.remember('signed-jwt');
    service
      .addSkill(4, {
        skill_id: 430,
        custom_name: null,
        proficiency: 'advanced',
        years_experience: 2,
      })
      .subscribe();
    service
      .updateSkill(4, 9, { proficiency: 'expert', years_experience: 3 })
      .subscribe();
    service.deleteSkill(4, 9).subscribe();

    const added = http.expectOne(
      (request) => request.url === '/api/profiles/4/skills' && request.method === 'POST',
    );
    const changed = http.expectOne(
      (request) => request.url === '/api/profiles/4/skills/9' && request.method === 'PATCH',
    );
    const removed = http.expectOne(
      (request) => request.url === '/api/profiles/4/skills/9' && request.method === 'DELETE',
    );
    expect(added.request.method).toBe('POST');
    expect(added.request.headers.get('Authorization')).toBe('Bearer signed-jwt');
    expect(changed.request.method).toBe('PATCH');
    expect(removed.request.method).toBe('DELETE');
    added.flush({
      id: 9,
      skill_id: 430,
      skill_name: 'FastAPI',
      custom_name: null,
      proficiency: 'advanced',
      years_experience: 2,
    });
    changed.flush({
      id: 9,
      skill_id: 430,
      skill_name: 'FastAPI',
      custom_name: null,
      proficiency: 'expert',
      years_experience: 3,
    });
    removed.flush(null);
  });
});
