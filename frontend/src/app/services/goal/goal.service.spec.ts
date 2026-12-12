import { provideHttpClient } from '@angular/common/http';
import { HttpTestingController, provideHttpClientTesting } from '@angular/common/http/testing';
import { TestBed } from '@angular/core/testing';

import { AuthService } from '../auth/auth.service';
import { GoalService } from './goal.service';

describe('GoalService', () => {
  let service: GoalService;
  let auth: AuthService;
  let http: HttpTestingController;

  beforeEach(() => {
    localStorage.clear();
    TestBed.configureTestingModule({
      providers: [provideHttpClient(), provideHttpClientTesting()],
    });
    service = TestBed.inject(GoalService);
    auth = TestBed.inject(AuthService);
    auth.remember('signed-jwt');
  });

  afterEach(() => {
    http.verify();
    localStorage.clear();
  });

  beforeEach(() => {
    http = TestBed.inject(HttpTestingController);
  });

  it('creates a goal with the stored token', () => {
    service
      .create(4, {
        title: 'Move to Angular',
        kind: 'stack',
        description: '',
        skills: [{ skill_id: 181, custom_name: null, required_proficiency: 'beginner' }],
        starting_skills: [{ skill_id: 9, custom_name: null, proficiency: 'intermediate' }],
      })
      .subscribe();

    const request = http.expectOne('/api/profiles/4/goals');
    expect(request.request.method).toBe('POST');
    expect(request.request.headers.get('Authorization')).toBe('Bearer signed-jwt');
    request.flush({ id: 1, skills: [] });
  });

  it('runs the gap and can remove a skill from it', () => {
    service.analyze(1).subscribe();
    const created = http.expectOne('/api/goals/1/gap-analysis');
    expect(created.request.method).toBe('POST');
    created.flush({ id: 8, missing: [] });

    service.removeSkill(8, 7).subscribe();
    const removed = http.expectOne('/api/gap-analyses/8/skills/7');
    expect(removed.request.method).toBe('DELETE');
    removed.flush({ id: 8, missing: [] });

    service.removeCustomSkill(8, 'HTMX').subscribe();
    const removedCustom = http.expectOne('/api/gap-analyses/8/custom-skills?name=HTMX');
    expect(removedCustom.request.method).toBe('DELETE');
    removedCustom.flush({ id: 8, missing: [] });

    service.upskillCheck(4).subscribe();
    const check = http.expectOne('/api/profiles/4/upskill-check');
    expect(check.request.method).toBe('GET');
    check.flush({ profile_id: 4, checked_skills: 1, suggestions: [] });
  });
});
