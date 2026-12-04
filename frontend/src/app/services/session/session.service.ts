import { HttpErrorResponse } from '@angular/common/http';
import { inject, Injectable, signal } from '@angular/core';
import { Router } from '@angular/router';
import { firstValueFrom } from 'rxjs';

import { AuthResponse, AuthUser } from '../auth/auth.models';
import { AuthService } from '../auth/auth.service';
import { CatalogSkill, Profile, SkillPreset } from '../profile/profile.models';
import { ProfileService } from '../profile/profile.service';

@Injectable({ providedIn: 'root' })
export class SessionService {
  private readonly auth = inject(AuthService);
  private readonly profiles = inject(ProfileService);
  private readonly router = inject(Router);

  readonly user = signal<AuthUser | null>(null);
  readonly profile = signal<Profile | null>(null);
  readonly catalog = signal<CatalogSkill[]>([]);
  readonly presets = signal<SkillPreset[]>([]);
  readonly loading = signal(false);
  readonly loadError = signal<string | null>(null);
  readonly notice = signal<string | null>(null);
  readonly banner = signal<string | null>(null);
  readonly accountMode = signal<'register' | 'login'>('register');

  adopt(result: AuthResponse, message: string): void {
    this.auth.remember(result.access_token);
    this.user.set(result.user);
    this.profile.set(result.profile);
    this.notice.set(message);
    this.banner.set(null);
    this.loadError.set(null);
  }

  setProfile(profile: Profile): void {
    this.profile.set(profile);
  }

  setUser(user: AuthUser): void {
    this.user.set(user);
  }

  logout(): void {
    this.auth.clear();
    this.user.set(null);
    this.profile.set(null);
    this.notice.set(null);
    this.accountMode.set('login');
  }

  async open(): Promise<void> {
    this.loading.set(true);
    this.loadError.set(null);
    try {
      const jobs: Promise<void>[] = [];
      if (this.catalog().length === 0) {
        jobs.push(this.loadCatalog());
      }
      if (!this.profile() && this.auth.token()) {
        jobs.push(this.loadAccount());
      }
      await Promise.all(jobs);
    } catch (error) {
      if (error instanceof HttpErrorResponse && error.status === 401) {
        this.logout();
        this.banner.set('Sign in again to open your profile.');
        await this.router.navigateByUrl('/');
        return;
      }
      this.loadError.set(
        'The API is not reachable. Start the Python server, then refresh this page.',
      );
    } finally {
      this.loading.set(false);
    }
  }

  private async loadCatalog(): Promise<void> {
    const [skills, presets] = await Promise.all([
      firstValueFrom(this.profiles.skills()),
      firstValueFrom(this.profiles.presets()),
    ]);
    this.catalog.set(skills);
    this.presets.set(presets);
  }

  private async loadAccount(): Promise<void> {
    const session = await firstValueFrom(this.auth.me());
    this.user.set(session.user);
    this.profile.set(session.profile);
  }
}
