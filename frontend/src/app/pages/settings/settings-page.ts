import { HttpErrorResponse } from '@angular/common/http';
import { Component, computed, inject, linkedSignal, signal } from '@angular/core';
import { firstValueFrom } from 'rxjs';

import { Button } from '../../components/button/button';
import { Spinner } from '../../components/spinner/spinner';
import { Card } from '../../components/card/card';
import { Field } from '../../components/field/field';
import { Notice } from '../../components/notice/notice';
import { AuthService } from '../../services/auth/auth.service';
import { ProfileService } from '../../services/profile/profile.service';
import { SessionService } from '../../services/session/session.service';

@Component({
  selector: 'app-settings-page',
  imports: [Button, Card, Field, Notice, Spinner],
  templateUrl: './settings-page.html',
  styleUrl: './settings-page.css',
})
export class SettingsPage {
  private readonly auth = inject(AuthService);
  private readonly profiles = inject(ProfileService);
  private readonly session = inject(SessionService);

  protected readonly displayName = linkedSignal(
    () => this.session.profile()?.display_name ?? '',
  );
  protected readonly hoursPerWeek = linkedSignal(
    () => (this.session.profile()?.weekly_minutes ?? 300) / 60,
  );
  protected readonly email = linkedSignal(() => this.session.user()?.email ?? '');
  protected readonly currentPassword = signal('');
  protected readonly newPassword = signal('');
  protected readonly saving = signal(false);
  protected readonly error = signal<string | null>(null);
  protected readonly notice = signal<string | null>(null);

  protected readonly needsPassword = computed(() => {
    const emailChanged = this.email().trim().toLowerCase() !== (this.session.user()?.email ?? '');
    return emailChanged || this.newPassword().length > 0;
  });

  protected readonly canSave = computed(() => {
    const name = this.displayName().trim();
    const hours = this.hoursPerWeek();
    if (this.saving() || name.length === 0 || name.length > 120) {
      return false;
    }
    if (!Number.isFinite(hours) || hours < 0.5 || hours > 40) {
      return false;
    }
    if (this.needsPassword() && this.currentPassword().length === 0) {
      return false;
    }
    if (this.newPassword().length > 0 && this.newPassword().length < 8) {
      return false;
    }
    return true;
  });

  protected onHours(value: string): void {
    const hours = Number(value);
    this.hoursPerWeek.set(Number.isFinite(hours) ? hours : 0);
    this.error.set(null);
    this.notice.set(null);
  }

  protected async save(): Promise<void> {
    if (!this.canSave()) {
      return;
    }
    this.saving.set(true);
    this.error.set(null);
    this.notice.set(null);
    const profile = this.session.profile();
    const user = this.session.user();
    if (!profile || !user) {
      this.saving.set(false);
      return;
    }
    const name = this.displayName().trim();
    const email = this.email().trim();
    const minutes = Math.round(this.hoursPerWeek() * 60);
    const nameChanged = name !== profile.display_name;
    const emailChanged = email.toLowerCase() !== user.email;
    const passwordChanged = this.newPassword().length > 0;
    const hoursChanged = minutes !== profile.weekly_minutes;
    const body: {
      display_name?: string;
      email?: string;
      current_password?: string;
      new_password?: string;
    } = {};
    if (nameChanged) {
      body.display_name = name;
    }
    if (emailChanged) {
      body.email = email;
    }
    if (passwordChanged) {
      body.new_password = this.newPassword();
    }
    if (this.needsPassword()) {
      body.current_password = this.currentPassword();
    }
    try {
      let nextUser = user;
      let nextProfile = profile;
      if (nameChanged || emailChanged || passwordChanged) {
        const updated = await firstValueFrom(this.auth.updateAccount(body));
        nextUser = updated.user;
        nextProfile = updated.profile;
      }
      if (hoursChanged) {
        nextProfile = await firstValueFrom(
          this.profiles.updateProfile(nextProfile.id, {
            display_name: nextProfile.display_name,
            weekly_minutes: minutes,
          }),
        );
      }
      this.session.setUser(nextUser);
      this.session.setProfile(nextProfile);
      this.currentPassword.set('');
      this.newPassword.set('');
      this.notice.set('Settings saved.');
    } catch (error) {
      this.error.set(this.readError(error));
    } finally {
      this.saving.set(false);
    }
  }

  private readError(error: unknown): string {
    if (error instanceof HttpErrorResponse) {
      const detail = error.error?.detail;
      if (typeof detail === 'string') {
        return detail;
      }
      if (error.status === 0) {
        return 'We can’t reach the app right now. Check your connection, then try again.';
      }
      if (error.status === 422) {
        return 'Check your name, email, and password, then save again.';
      }
    }
    return 'We couldn’t save these settings. Try again.';
  }
}
