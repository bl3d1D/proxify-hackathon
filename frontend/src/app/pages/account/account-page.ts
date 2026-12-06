import { HttpErrorResponse } from '@angular/common/http';
import { Component, computed, inject, input, linkedSignal, signal } from '@angular/core';
import { Router } from '@angular/router';
import { firstValueFrom } from 'rxjs';

import { Button } from '../../components/button/button';
import { Spinner } from '../../components/spinner/spinner';
import { Card } from '../../components/card/card';
import { Field } from '../../components/field/field';
import { Notice } from '../../components/notice/notice';
import { AuthService } from '../../services/auth/auth.service';
import { SessionService } from '../../services/session/session.service';

@Component({
  selector: 'app-account-page',
  imports: [Button, Card, Field, Notice, Spinner],
  templateUrl: './account-page.html',
})
export class AccountPage {
  private readonly auth = inject(AuthService);
  private readonly session = inject(SessionService);
  private readonly router = inject(Router);

  readonly initialMode = input<'register' | 'login'>('register');
  readonly banner = input<string | null>(null);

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
      this.password.set('');
      this.session.adopt(
        result,
        registering
          ? 'Account created. Add the skills you use now.'
          : 'You’re signed in. Your goals are ready.',
      );
      await this.router.navigateByUrl('/goal');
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
        return 'We can’t reach the app right now. Check your connection, then try again.';
      }
      if (error.status === 422) {
        return 'Use a real email, a password of at least 8 characters, and your full name.';
      }
    }
    return 'We couldn’t open this account. Try again.';
  }
}
