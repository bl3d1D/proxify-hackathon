import { provideHttpClient } from '@angular/common/http';
import { HttpTestingController, provideHttpClientTesting } from '@angular/common/http/testing';
import { TestBed } from '@angular/core/testing';

import { AuthService } from '../auth/auth.service';
import { PathService } from './path.service';

describe('PathService', () => {
  let service: PathService;
  let http: HttpTestingController;

  beforeEach(() => {
    localStorage.clear();
    TestBed.configureTestingModule({
      providers: [provideHttpClient(), provideHttpClientTesting()],
    });
    service = TestBed.inject(PathService);
    TestBed.inject(AuthService).remember('signed-jwt');
    http = TestBed.inject(HttpTestingController);
  });

  afterEach(() => {
    http.verify();
    localStorage.clear();
  });

  it('schedules a goal with the stored token', () => {
    service.create(4).subscribe();
    const request = http.expectOne('/api/goals/4/learning-paths');
    expect(request.request.method).toBe('POST');
    expect(request.request.headers.get('Authorization')).toBe('Bearer signed-jwt');
    request.flush({ id: 1, steps: [] });
  });

  it('loads lessons and sends the chosen answers', () => {
    service.lessons(9).subscribe();
    const loaded = http.expectOne('/api/learning-steps/9/lessons');
    expect(loaded.request.method).toBe('GET');
    loaded.flush({ step_id: 9, lessons: [] });

    service.answer(9, 1, [0, 1]).subscribe();
    const answered = http.expectOne('/api/learning-steps/9/lessons/1');
    expect(answered.request.body).toEqual({ choices: [0, 1] });
    answered.flush({ learned: true, goal_percent: 5 });
  });

  it('completes a step and can move the remaining ones', () => {
    service.complete(9).subscribe();
    const completed = http.expectOne('/api/learning-steps/9/complete');
    expect(completed.request.method).toBe('POST');
    completed.flush({ id: 9, status: 'completed' });

    service
      .reschedule(3, { weekly_minutes: 60, as_of: '2026-12-05', missed_days: 2 })
      .subscribe();
    const moved = http.expectOne('/api/learning-paths/3/reschedule');
    expect(moved.request.body).toEqual({
      weekly_minutes: 60,
      as_of: '2026-12-05',
      missed_days: 2,
    });
    moved.flush({ id: 3, steps: [] });
  });
});
