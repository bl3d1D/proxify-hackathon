import { HttpClient } from '@angular/common/http';
import { inject, Injectable } from '@angular/core';
import { Observable } from 'rxjs';

import { AuthService } from '../auth/auth.service';
import {
  CatalogSkill,
  Proficiency,
  Profile,
  ProfileSkill,
  ProfileStrength,
} from './profile.models';

@Injectable({ providedIn: 'root' })
export class ProfileService {
  private readonly http = inject(HttpClient);
  private readonly auth = inject(AuthService);

  skills(): Observable<CatalogSkill[]> {
    return this.http.get<CatalogSkill[]>('/api/skills');
  }

  getProfile(id: number): Observable<Profile> {
    return this.http.get<Profile>(`/api/profiles/${id}`, this.options());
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
      skill_id?: number | null;
      custom_name?: string | null;
      proficiency: Proficiency;
      years_experience: number;
    },
  ): Observable<ProfileSkill> {
    return this.http.post<ProfileSkill>(
      `/api/profiles/${profileId}/skills`,
      body,
      this.options(),
    );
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

  removeSkill(profileId: number, rowId: number): Observable<void> {
    return this.http.delete<void>(`/api/profiles/${profileId}/skills/${rowId}`, this.options());
  }

  strength(profileId: number): Observable<ProfileStrength> {
    return this.http.get<ProfileStrength>(`/api/profiles/${profileId}/strength`, this.options());
  }

  private options(): { headers?: { Authorization: string } } {
    const token = this.auth.token();
    if (!token) {
      return {};
    }
    return { headers: { Authorization: `Bearer ${token}` } };
  }
}