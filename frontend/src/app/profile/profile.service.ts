import { HttpClient } from '@angular/common/http';
import { inject, Injectable } from '@angular/core';
import { Observable } from 'rxjs';

import {
  CatalogSkill,
  Proficiency,
  Profile,
  ProfileSkill,
  ProfileSummary,
  SkillPreset,
} from './profile.models';

@Injectable({ providedIn: 'root' })
export class ProfileService {
  private readonly http = inject(HttpClient);

  skills(): Observable<CatalogSkill[]> {
    return this.http.get<CatalogSkill[]>('/api/skills');
  }

  presets(): Observable<SkillPreset[]> {
    return this.http.get<SkillPreset[]>('/api/skill-presets');
  }

  listProfiles(): Observable<ProfileSummary[]> {
    return this.http.get<ProfileSummary[]>('/api/profiles');
  }

  getProfile(id: number): Observable<Profile> {
    return this.http.get<Profile>(`/api/profiles/${id}`);
  }

  createProfile(body: { display_name: string; weekly_minutes: number }): Observable<Profile> {
    return this.http.post<Profile>('/api/profiles', body);
  }

  updateProfile(
    id: number,
    body: { display_name: string; weekly_minutes: number },
  ): Observable<Profile> {
    return this.http.patch<Profile>(`/api/profiles/${id}`, body);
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
    return this.http.post<ProfileSkill>(`/api/profiles/${profileId}/skills`, body);
  }

  updateSkill(
    profileId: number,
    rowId: number,
    body: { proficiency: Proficiency; years_experience: number },
  ): Observable<ProfileSkill> {
    return this.http.patch<ProfileSkill>(`/api/profiles/${profileId}/skills/${rowId}`, body);
  }

  deleteSkill(profileId: number, rowId: number): Observable<void> {
    return this.http.delete<void>(`/api/profiles/${profileId}/skills/${rowId}`);
  }
}
