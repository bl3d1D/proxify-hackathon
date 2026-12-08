import { Routes } from '@angular/router';

import { GoalPage } from './pages/goal/goal-page';
import { LessonPage } from './pages/lesson/lesson-page';
import { NotesPage } from './pages/notes/notes-page';
import { PathPage } from './pages/path/path-page';
import { ProgressPage } from './pages/progress/progress-page';
import { SettingsPage } from './pages/settings/settings-page';
import { ShellPage } from './pages/shell/shell-page';
import { HomePage } from './pages/home/home-page';
import { authGuard } from './guards/auth/auth.guard';

export const routes: Routes = [
  { path: '', pathMatch: 'full', component: HomePage },
  {
    path: '',
    component: ShellPage,
    canActivate: [authGuard],
    children: [
      { path: 'profile', redirectTo: 'goal', pathMatch: 'full' },
      { path: 'goal', component: GoalPage },
      { path: 'path', component: PathPage },
      { path: 'learn/:stepId', component: LessonPage },
      { path: 'progress', component: ProgressPage },
      { path: 'notes', component: NotesPage },
      { path: 'settings', component: SettingsPage },
    ],
  },
];
