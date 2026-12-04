import { Component, input, output } from '@angular/core';
import { RouterLink, RouterLinkActive } from '@angular/router';

import { Button } from '../button/button';
import { Logo } from '../logo/logo';

export interface SidebarLink {
  path: string;
  label: string;
}

@Component({
  selector: 'app-sidebar',
  imports: [RouterLink, RouterLinkActive, Logo, Button],
  templateUrl: './sidebar.html',
  styleUrl: './sidebar.css',
})
export class Sidebar {
  readonly name = input('');
  readonly email = input('');
  readonly links = input.required<SidebarLink[]>();
  readonly loggedOut = output<void>();
}
