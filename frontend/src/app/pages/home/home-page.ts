import { Component, inject, signal } from '@angular/core';
import { Router } from '@angular/router';

import { Logo } from '../../components/logo/logo';
import { AuthService } from '../../services/auth/auth.service';
import { SessionService } from '../../services/session/session.service';
import { AccountPage } from '../account/account-page';

@Component({
  selector: 'app-home-page',
  imports: [AccountPage, Logo],
  templateUrl: './home-page.html',
  styleUrl: './home-page.css',
})
export class HomePage {
  private readonly auth = inject(AuthService);
  private readonly router = inject(Router);
  protected readonly session = inject(SessionService);
  protected readonly ready = signal(!this.auth.token());

  constructor() {
    if (this.auth.token()) {
      void this.router.navigateByUrl('/profile');
    }
  }
}
