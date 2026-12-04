import { HttpErrorResponse } from '@angular/common/http';
import { Component, computed, inject, linkedSignal, signal } from '@angular/core';
import { firstValueFrom } from 'rxjs';

import { Button } from '../../components/button/button';
import { Card } from '../../components/card/card';
import { Field } from '../../components/field/field';
import { Notice } from '../../components/notice/notice';
import { AuthService } from '../../services/auth/auth.service';
import { SessionService } from '../../services/session/session.service';

@Component({
  selector: 'app-settings-page',
  imports: [Button, Card, Field, Notice],
  templateUrl: './settings-page.html',
  styleUrl: './settings-page.css',
})
export class SettingsPage {
  private readonly auth = inject(AuthService);
  private readonly session = inject(SessionService);

  protected readonly displayName = linkedSignal(
    () => this.session.profile()?.display_name ?? '',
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
    if (this.saving() || name.length === 0 || name.length > 120) {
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

  protected async save(): Promise<void> {
    if (!this.canSave()) {
      return;
    }
    this.saving.set(true);
    this.error.set(null);
    this.notice.set(null);
    const body: {
      display_name: string;
      email?: string;
      current_password?: string;
      new_password?: string;
    } = { display_name: this.displayName().trim() };
    const email = this.email().trim();
    if (email.toLowerCase() !== (this.session.user()?.email ?? '')) {
      body.email = email;
    }
    if (this.newPassword()) {
      body.new_password = this.newPassword();
    }
    if (this.needsPassword()) {
      body.current_password = this.currentPassword();
    }
    try {
      const updated = await firstValueFrom(this.auth.updateAccount(body));
      this.session.setUser(updated.user);
      this.session.setProfile(updated.profile);
      this.currentPassword.set('');
      this.newPassword.set('');
      this.notice.set('Account saved.');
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
        return 'The API is not reachable.';
      }
      if (error.status === 422) {
        return 'Check the name, the email, and the password, then save again.';
      }
    }
    return 'The account could not be saved.';
  }
}
