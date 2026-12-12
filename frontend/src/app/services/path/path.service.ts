import { HttpClient } from '@angular/common/http';
import { inject, Injectable } from '@angular/core';
import { Observable } from 'rxjs';

import { AuthService } from '../auth/auth.service';
import {
  AgentStatus,
  CareerChatRequest,
  CareerChatResponse,
  CoachRequest,
  CoachResponse,
  LessonResult,
  LearningPath,
  LearningStep,
  Lessons,
  PathProgress,
  RescheduleBody,
} from './path.models';

@Injectable({ providedIn: 'root' })
export class PathService {
  private readonly http = inject(HttpClient);
  private readonly auth = inject(AuthService);

  agentStatus(): Observable<AgentStatus> {
    return this.http.get<AgentStatus>('/api/agent/status');
  }

  careerChat(body: CareerChatRequest): Observable<CareerChatResponse> {
    return this.http.post<CareerChatResponse>('/api/agent/chat', body, this.options());
  }

  latest(goalId: number): Observable<LearningPath> {
    return this.http.get<LearningPath>(`/api/goals/${goalId}/learning-path`, this.options());
  }

  create(goalId: number, simulateFailure = false): Observable<LearningPath> {
    const query = simulateFailure ? '?simulate_failure=true' : '';
    return this.http.post<LearningPath>(
      `/api/goals/${goalId}/learning-paths${query}`,
      {},
      this.options(),
    );
  }

  start(stepId: number): Observable<LearningStep> {
    return this.http.post<LearningStep>(`/api/learning-steps/${stepId}/start`, {}, this.options());
  }

  lessons(stepId: number): Observable<Lessons> {
    return this.http.get<Lessons>(`/api/learning-steps/${stepId}/lessons`, this.options());
  }

  answer(stepId: number, lesson: number, choices: number[]): Observable<LessonResult> {
    return this.http.post<LessonResult>(
      `/api/learning-steps/${stepId}/lessons/${lesson}`,
      { choices },
      this.options(),
    );
  }

  coach(stepId: number, body: CoachRequest): Observable<CoachResponse> {
    return this.http.post<CoachResponse>(
      `/api/learning-steps/${stepId}/coach`,
      body,
      this.options(),
    );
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

  addStep(
    pathId: number,
    body: { skill_id?: number | null; custom_name?: string | null },
  ): Observable<LearningPath> {
    return this.http.post<LearningPath>(
      `/api/learning-paths/${pathId}/steps`,
      body,
      this.options(),
    );
  }

  removeStep(pathId: number, stepId: number): Observable<LearningPath> {
    return this.http.delete<LearningPath>(
      `/api/learning-paths/${pathId}/steps/${stepId}`,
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
