import { HttpClient } from '@angular/common/http';
import { inject, Injectable } from '@angular/core';
import { Observable } from 'rxjs';

import {
  CatalogSkill,
  CreatedProfile,
  Proficiency,
  Profile,
  ProfileSkill,
  SkillPreset,
} from './profile.models';

@Injectable({ providedIn: 'root' })
export class ProfileService {
  private readonly http = inject(HttpClient);
  private accessToken: string | null = null;

  useToken(token: string | null): void {
    this.accessToken = token;
  }

  skills(): Observable<CatalogSkill[]> {
    return this.http.get<CatalogSkill[]>('/api/skills');
  }

  presets(): Observable<SkillPreset[]> {
    return this.http.get<SkillPreset[]>('/api/skill-presets');
  }

  getProfile(id: number): Observable<Profile> {
    return this.http.get<Profile>(`/api/profiles/${id}`, this.options());
  }

  createProfile(body: { display_name: string; weekly_minutes: number }): Observable<CreatedProfile> {
    return this.http.post<CreatedProfile>('/api/profiles', body);
  }

  updateProfile(
    id: number,
    body: { display_name: string; weekly_minutes: number },
  ): Observable<Profile> {
    return this.http.patch<Profile>(`/api/profiles/${id}`, body, this.options());
  }

  addSkill(
    profileId: number,
    body: {
      skill_id: number | null;
      custom_name: string | null;
      proficiency: Proficiency;
      years_experience: number;
    },
  ): Observable<ProfileSkill> {
    return this.http.post<ProfileSkill>(`/api/profiles/${profileId}/skills`, body, this.options());
  }

  updateSkill(
    profileId: number,
    rowId: number,
    body: { proficiency: Proficiency; years_experience: number },
  ): Observable<ProfileSkill> {
    return this.http.patch<ProfileSkill>(
      `/api/profiles/${profileId}/skills/${rowId}`,
      body,
      this.options(),
    );
  }

  deleteSkill(profileId: number, rowId: number): Observable<void> {
    return this.http.delete<void>(`/api/profiles/${profileId}/skills/${rowId}`, this.options());
  }

  private options(): { headers?: { Authorization: string } } {
    if (!this.accessToken) {
      return {};
    }
    return { headers: { Authorization: `Bearer ${this.accessToken}` } };
  }
}
