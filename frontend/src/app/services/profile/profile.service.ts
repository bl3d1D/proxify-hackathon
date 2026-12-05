import { HttpClient } from '@angular/common/http';
import { inject, Injectable } from '@angular/core';
import { Observable } from 'rxjs';

import { AuthService } from '../auth/auth.service';
import { CatalogSkill, Profile } from './profile.models';

@Injectable({ providedIn: 'root' })
export class ProfileService {
  private readonly http = inject(HttpClient);
  private readonly auth = inject(AuthService);

  skills(): Observable<CatalogSkill[]> {
    return this.http.get<CatalogSkill[]>('/api/skills');
  }

  updateProfile(
    id: number,
    body: { display_name: string; weekly_minutes: number },
  ): Observable<Profile> {
    return this.http.patch<Profile>(`/api/profiles/${id}`, body, this.options());
  }

  private options(): { headers?: { Authorization: string } } {
    const token = this.auth.token();
    if (!token) {
      return {};
    }
    return { headers: { Authorization: `Bearer ${token}` } };
  }
}