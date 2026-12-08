import { HttpClient } from '@angular/common/http';
import { inject, Injectable } from '@angular/core';
import { Observable } from 'rxjs';

import { AuthService } from '../auth/auth.service';
import { GapAnalysis, Goal, GoalWrite, UpskillCheck } from './goal.models';

@Injectable({ providedIn: 'root' })
export class GoalService {
  private readonly http = inject(HttpClient);
  private readonly auth = inject(AuthService);

  upskillCheck(profileId: number): Observable<UpskillCheck> {
    return this.http.get<UpskillCheck>(
      `/api/profiles/${profileId}/upskill-check`,
      this.options(),
    );
  }

  list(profileId: number): Observable<Goal[]> {
    return this.http.get<Goal[]>(`/api/profiles/${profileId}/goals`, this.options());
  }

  create(profileId: number, body: GoalWrite): Observable<Goal> {
    return this.http.post<Goal>(`/api/profiles/${profileId}/goals`, body, this.options());
  }

  analyze(goalId: number): Observable<GapAnalysis> {
    return this.http.post<GapAnalysis>(`/api/goals/${goalId}/gap-analysis`, {}, this.options());
  }

  latest(goalId: number): Observable<GapAnalysis> {
    return this.http.get<GapAnalysis>(`/api/goals/${goalId}/gap-analysis`, this.options());
  }

  removeSkill(analysisId: number, skillId: number): Observable<GapAnalysis> {
    return this.http.delete<GapAnalysis>(
      `/api/gap-analyses/${analysisId}/skills/${skillId}`,
      this.options(),
    );
  }

  removeCustomSkill(analysisId: number, name: string): Observable<GapAnalysis> {
    return this.http.delete<GapAnalysis>(
      `/api/gap-analyses/${analysisId}/custom-skills?name=${encodeURIComponent(name)}`,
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