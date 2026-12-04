import { HttpClient } from '@angular/common/http';
import { inject, Injectable } from '@angular/core';
import { Observable } from 'rxjs';

import { AuthService } from '../auth/auth.service';
import { GapAnalysis, Goal, GoalSkillWrite, GoalWrite } from './goal.models';

@Injectable({ providedIn: 'root' })
export class GoalService {
  private readonly http = inject(HttpClient);
  private readonly auth = inject(AuthService);

  list(profileId: number): Observable<Goal[]> {
    return this.http.get<Goal[]>(`/api/profiles/${profileId}/goals`, this.options());
  }

  create(profileId: number, body: GoalWrite): Observable<Goal> {
    return this.http.post<Goal>(`/api/profiles/${profileId}/goals`, body, this.options());
  }

  update(goalId: number, body: Omit<GoalWrite, 'skills'>): Observable<Goal> {
    return this.http.patch<Goal>(`/api/goals/${goalId}`, body, this.options());
  }

  replaceSkills(goalId: number, skills: GoalSkillWrite[]): Observable<Goal> {
    return this.http.put<Goal>(`/api/goals/${goalId}/skills`, { skills }, this.options());
  }

  analyze(goalId: number): Observable<GapAnalysis> {
    return this.http.post<GapAnalysis>(`/api/goals/${goalId}/gap-analysis`, {}, this.options());
  }

  latest(goalId: number): Observable<GapAnalysis> {
    return this.http.get<GapAnalysis>(`/api/goals/${goalId}/gap-analysis`, this.options());
  }

  addSkill(analysisId: number, skillId: number): Observable<GapAnalysis> {
    return this.http.post<GapAnalysis>(
      `/api/gap-analyses/${analysisId}/skills`,
      { skill_id: skillId },
      this.options(),
    );
  }

  removeSkill(analysisId: number, skillId: number): Observable<GapAnalysis> {
    return this.http.delete<GapAnalysis>(
      `/api/gap-analyses/${analysisId}/skills/${skillId}`,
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
