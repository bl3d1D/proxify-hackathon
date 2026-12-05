import { HttpClient } from '@angular/common/http';
import { inject, Injectable } from '@angular/core';
import { Observable } from 'rxjs';

import { AuthService } from '../auth/auth.service';
import { LearningPath, LearningStep, PathProgress, RescheduleBody } from './path.models';

@Injectable({ providedIn: 'root' })
export class PathService {
  private readonly http = inject(HttpClient);
  private readonly auth = inject(AuthService);

  latest(goalId: number): Observable<LearningPath> {
    return this.http.get<LearningPath>(`/api/goals/${goalId}/learning-path`, this.options());
  }

  create(goalId: number): Observable<LearningPath> {
    return this.http.post<LearningPath>(`/api/goals/${goalId}/learning-paths`, {}, this.options());
  }

  start(stepId: number): Observable<LearningStep> {
    return this.http.post<LearningStep>(`/api/learning-steps/${stepId}/start`, {}, this.options());
  }

  complete(stepId: number): Observable<LearningStep> {
    return this.http.post<LearningStep>(
      `/api/learning-steps/${stepId}/complete`,
      {},
      this.options(),
    );
  }

  progress(pathId: number): Observable<PathProgress> {
    return this.http.get<PathProgress>(`/api/learning-paths/${pathId}/progress`, this.options());
  }

  reschedule(pathId: number, body: RescheduleBody): Observable<LearningPath> {
    return this.http.post<LearningPath>(
      `/api/learning-paths/${pathId}/reschedule`,
      body,
      this.options(),
    );
  }

  private options(): { headers?: { Authorization: string } } {
    const token = this.auth.token();
    if (!token) {
      return {};
    }
    return { headers: { Authorization: `Bearer ${token}` } };
  }
}
