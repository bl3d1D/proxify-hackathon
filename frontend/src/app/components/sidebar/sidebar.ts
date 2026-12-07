import { Component, inject, input, output, signal } from '@angular/core';
import { NavigationEnd, Router, RouterLink, RouterLinkActive } from '@angular/router';
import { filter } from 'rxjs';

import { Button } from '../button/button';
import { Icon } from '../icon/icon';
import { Logo } from '../logo/logo';

export interface SidebarLink {
  path: string;
  label: string;
}

@Component({
  selector: 'app-sidebar',
  imports: [RouterLink, RouterLinkActive, Logo, Button, Icon],
  templateUrl: './sidebar.html',
  styleUrl: './sidebar.css',
  host: {
    '(document:keydown.escape)': 'close()',
  },
})
export class Sidebar {
  private readonly router = inject(Router);

  readonly name = input('');
  readonly email = input('');
  readonly links = input.required<SidebarLink[]>();
  readonly loggedOut = output<void>();
  protected readonly open = signal(false);

  constructor() {
    this.router.events
      .pipe(filter((event) => event instanceof NavigationEnd))
      .subscribe(() => this.close());
  }

  protected toggle(): void {
    this.open.update((open) => !open);
  }

  protected close(): void {
    this.open.set(false);
  }

  protected logout(): void {
    this.close();
    this.loggedOut.emit();
  }
}
