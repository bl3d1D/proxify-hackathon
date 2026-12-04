import { HttpErrorResponse } from '@angular/common/http';
import { Component, inject, signal } from '@angular/core';
import { firstValueFrom } from 'rxjs';

import { Button } from '../../components/button/button';
import { Card } from '../../components/card/card';
import { AuthResponse } from '../../services/auth/auth.models';
import { AuthService } from '../../services/auth/auth.service';
import { CatalogSkill, Profile, SkillPreset } from '../../services/profile/profile.models';
import { ProfileService } from '../../services/profile/profile.service';
import { AccountPage } from '../account/account-page';
import { ProfilePage } from '../profile/profile-page';

@Component({
  selector: 'app-home-page',
  imports: [AccountPage, ProfilePage, Button, Card],
  templateUrl: './home-page.html',
})
export class HomePage {
  private readonly auth = inject(AuthService);
  private readonly profiles = inject(ProfileService);

  protected readonly loading = signal(true);
  protected readonly loadError = signal<string | null>(null);
  protected readonly accountBanner = signal<string | null>(null);
  protected readonly accountMode = signal<'register' | 'login'>('register');
  protected readonly accountEmail = signal<string | null>(null);
  protected readonly notice = signal<string | null>(null);
  protected readonly catalog = signal<CatalogSkill[]>([]);
  protected readonly presets = signal<SkillPreset[]>([]);
  protected readonly profile = signal<Profile | null>(null);

  constructor() {
    void this.load();
  }

  protected onSignedIn(event: { result: AuthResponse; message: string }): void {
    this.accountEmail.set(event.result.user.email);
    this.profile.set(event.result.profile);
    this.notice.set(event.message);
    this.accountBanner.set(null);
    this.loadError.set(null);
  }

  protected logout(): void {
    this.auth.clear();
    this.accountEmail.set(null);
    this.profile.set(null);
    this.notice.set(null);
    this.accountMode.set('login');
    this.accountBanner.set(null);
  }

  private async load(): Promise<void> {
    this.loading.set(true);
    this.loadError.set(null);
    try {
      const [skills, presets] = await Promise.all([
        firstValueFrom(this.profiles.skills()),
        firstValueFrom(this.profiles.presets()),
      ]);
      this.catalog.set(skills);
      this.presets.set(presets);
      if (this.auth.token()) {
        await this.restoreSession();
      }
    } catch {
      this.loadError.set(
        'The API is not reachable. Start the Python server, then refresh this page.',
      );
    } finally {
      this.loading.set(false);
    }
  }

  private async restoreSession(): Promise<void> {
    try {
      const session = await firstValueFrom(this.auth.me());
      this.accountEmail.set(session.user.email);
      this.profile.set(session.profile);
    } catch (error) {
      this.auth.clear();
      this.accountEmail.set(null);
      this.profile.set(null);
      if (error instanceof HttpErrorResponse && error.status === 401) {
        this.accountMode.set('login');
        this.accountBanner.set('Sign in again to open your profile.');
        return;
      }
      throw error;
    }
  }
}
