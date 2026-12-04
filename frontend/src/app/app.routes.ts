import { Routes } from '@angular/router';

import { GoalPage } from './pages/goal/goal-page';
import { ProfilePage } from './pages/profile/profile-page';
import { SettingsPage } from './pages/settings/settings-page';
import { ShellPage } from './pages/shell/shell-page';
import { HomePage } from './pages/home/home-page';
import { authGuard } from './services/auth/auth.guard';

export const routes: Routes = [
  { path: '', pathMatch: 'full', component: HomePage },
  {
    path: '',
    component: ShellPage,
    canActivate: [authGuard],
    children: [
      { path: 'profile', component: ProfilePage },
      { path: 'goal', component: GoalPage },
      { path: 'settings', component: SettingsPage },
    ],
  },
];
