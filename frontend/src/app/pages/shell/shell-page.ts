import { Component, inject } from '@angular/core';
import { Router, RouterOutlet } from '@angular/router';

import { Sidebar, SidebarLink } from '../../components/sidebar/sidebar';
import { SessionService } from '../../services/session/session.service';

@Component({
  selector: 'app-shell-page',
  imports: [RouterOutlet, Sidebar],
  templateUrl: './shell-page.html',
  styleUrl: './shell-page.css',
})
export class ShellPage {
  protected readonly session = inject(SessionService);
  private readonly router = inject(Router);

  protected readonly links: SidebarLink[] = [
    { path: '/profile', label: 'Profile' },
    { path: '/goal', label: 'Goal' },
    { path: '/settings', label: 'Settings' },
    // Later features add a link here.
  ];

  constructor() {
    void this.session.open();
  }

  protected logout(): void {
    this.session.logout();
    void this.router.navigateByUrl('/');
  }
}
