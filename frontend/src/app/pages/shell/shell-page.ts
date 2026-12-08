import { Component, inject } from '@angular/core';
import { Router, RouterOutlet } from '@angular/router';

import { CareerChat } from '../../components/career-chat/career-chat';
import { Sidebar, SidebarLink } from '../../components/sidebar/sidebar';
import { Spinner } from '../../components/spinner/spinner';
import { SessionService } from '../../services/session/session.service';

@Component({
  selector: 'app-shell-page',
  imports: [CareerChat, RouterOutlet, Sidebar, Spinner],
  templateUrl: './shell-page.html',
  styleUrl: './shell-page.css',
})
export class ShellPage {
  protected readonly session = inject(SessionService);
  private readonly router = inject(Router);

  protected readonly links: SidebarLink[] = [
    { path: '/goal', label: 'Goal' },
    { path: '/path', label: 'Path' },
    { path: '/progress', label: 'Progress' },
    { path: '/notes', label: 'Notes' },
    { path: '/settings', label: 'Settings' },
  ];

  constructor() {
    void this.session.open();
  }

  protected logout(): void {
    this.session.logout();
    void this.router.navigateByUrl('/');
  }
}
