import { HttpClient } from '@angular/common/http';
import { inject, Injectable } from '@angular/core';
import { Observable } from 'rxjs';

import { Profile } from '../profile/profile.models';

const SESSION_KEY = 'metamorphosis.session';

export interface AuthUser {
  id: number;
  email: string;
}

export interface AuthResponse {
  access_token: string;
  token_type: string;
  user: AuthUser;
  profile: Profile;
}

export interface SessionResponse {
  user: AuthUser;
  profile: Profile;
}

@Injectable({ providedIn: 'root' })
export class AuthService {
  private readonly http = inject(HttpClient);
  private accessToken: string | null = null;

  constructor() {
    localStorage.removeItem('metamorphosis.profile');
    localStorage.removeItem('metamorphosis.profileId');
    const raw = localStorage.getItem(SESSION_KEY);
    if (!raw) {
      return;
    }
    try {
      const parsed = JSON.parse(raw) as { accessToken?: string };
      if (typeof parsed.accessToken === 'string' && parsed.accessToken) {
        this.accessToken = parsed.accessToken;
        return;
      }
    } catch {
      // A broken session is the same as being signed out.
    }
    localStorage.removeItem(SESSION_KEY);
  }

  token(): string | null {
    return this.accessToken;
  }

  register(body: {
    email: string;
    password: string;
    display_name: string;
  }): Observable<AuthResponse> {
    return this.http.post<AuthResponse>('/api/auth/register', body);
  }

  login(body: { email: string; password: string }): Observable<AuthResponse> {
    return this.http.post<AuthResponse>('/api/auth/login', body);
  }

  me(): Observable<SessionResponse> {
    return this.http.get<SessionResponse>('/api/auth/me', this.options());
  }

  remember(accessToken: string): void {
    this.accessToken = accessToken;
    localStorage.setItem(SESSION_KEY, JSON.stringify({ accessToken }));
  }

  clear(): void {
    this.accessToken = null;
    localStorage.removeItem(SESSION_KEY);
  }

  private options(): { headers?: { Authorization: string } } {
    if (!this.accessToken) {
      return {};
    }
    return { headers: { Authorization: `Bearer ${this.accessToken}` } };
  }
}
