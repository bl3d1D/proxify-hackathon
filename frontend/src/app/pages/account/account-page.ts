import { HttpErrorResponse } from '@angular/common/http';
import { Component, computed, inject, input, linkedSignal, output, signal } from '@angular/core';
import { firstValueFrom } from 'rxjs';

import { Button } from '../../components/button/button';
import { Card } from '../../components/card/card';
import { Field } from '../../components/field/field';
import { Notice } from '../../components/notice/notice';
import { AuthResponse } from '../../services/auth/auth.models';
import { AuthService } from '../../services/auth/auth.service';

@Component({
  selector: 'app-account-page',
  imports: [Button, Card, Field, Notice],
  templateUrl: './account-page.html',
})
export class AccountPage {
  private readonly auth = inject(AuthService);

  readonly initialMode = input<'register' | 'login'>('register');
  readonly banner = input<string | null>(null);
  readonly signedIn = output<{ result: AuthResponse; message: string }>();

  protected readonly mode = linkedSignal(() => this.initialMode());
  protected readonly email = signal('');
  protected readonly password = signal('');
  protected readonly displayName = signal('');
  protected readonly busy = signal(false);
  protected readonly error = signal<string | null>(null);

  protected readonly canSubmit = computed(() => {
    const email = this.email().trim();
    const password = this.password();
    if (this.busy() || !email.includes('@') || !email.includes('.')) {
      return false;
    }
    if (this.mode() === 'register') {
      return password.length >= 8 && this.displayName().trim().length > 0;
    }
    return password.length > 0;
  });

  protected toggleMode(): void {
    this.mode.set(this.mode() === 'register' ? 'login' : 'register');
    this.password.set('');
    this.error.set(null);
  }

  protected async submit(): Promise<void> {
    if (!this.canSubmit()) {
      return;
    }
    this.busy.set(true);
    this.error.set(null);
    const email = this.email().trim();
    const password = this.password();
    const registering = this.mode() === 'register';
    try {
      const result = registering
        ? await firstValueFrom(
            this.auth.register({
              email,
              password,
              display_name: this.displayName().trim(),
            }),
          )
        : await firstValueFrom(this.auth.login({ email, password }));
      this.auth.remember(result.access_token);
      this.password.set('');
      this.signedIn.emit({
        result,
        message: registering
          ? 'Account created. This profile is saved to it.'
          : 'Signed in. This is the profile saved for your account.',
      });
    } catch (error) {
      this.error.set(this.readError(error));
    } finally {
      this.busy.set(false);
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
        return 'Use a real email, a password of at least 8 characters, and a name.';
      }
    }
    return 'The account could not be opened.';
  }
}
