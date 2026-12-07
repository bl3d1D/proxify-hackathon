import { HttpErrorResponse } from '@angular/common/http';
import { Component, inject, signal } from '@angular/core';
import { Router } from '@angular/router';
import { firstValueFrom } from 'rxjs';

import { Button } from '../../components/button/button';
import { Icon } from '../../components/icon/icon';
import { Spinner } from '../../components/spinner/spinner';
import { Card } from '../../components/card/card';
import { Notice } from '../../components/notice/notice';
import { Goal } from '../../services/goal/goal.models';
import { GoalService } from '../../services/goal/goal.service';
import { dayLabel, hoursLabel, LearningPath, statusLabel } from '../../services/path/path.models';
import { PathService } from '../../services/path/path.service';
import { SessionService } from '../../services/session/session.service';

interface PathCard {
  goal: Goal;
  path: LearningPath | null;
}

@Component({
  selector: 'app-path-page',
  imports: [Button, Card, Icon, Notice, Spinner],
  templateUrl: './path-page.html',
  styleUrl: './path-page.css',
})
export class PathPage {
  private readonly goals = inject(GoalService);
  private readonly paths = inject(PathService);
  private readonly session = inject(SessionService);
  private readonly router = inject(Router);

  protected readonly ready = signal(false);
  protected readonly cards = signal<PathCard[]>([]);
  protected readonly error = signal<string | null>(null);
  protected readonly busy = signal(false);
  protected readonly dayLabel = dayLabel;
  protected readonly hoursLabel = hoursLabel;
  protected readonly statusLabel = statusLabel;

  constructor() {
    void this.load();
  }

  protected nextId(path: LearningPath): number | null {
    const open = path.steps.find((step) => step.status !== 'completed');
    return open ? open.id : null;
  }

  protected async schedule(goalId: number): Promise<void> {
    this.busy.set(true);
    this.error.set(null);
    try {
      await firstValueFrom(this.paths.create(goalId));
      await this.load();
    } catch (error) {
      this.error.set(this.detail(error, 'We couldn’t save this schedule. Try again.'));
    } finally {
      this.busy.set(false);
    }
  }

  protected openLessons(stepId: number): void {
    void this.router.navigate(['/learn', stepId]);
  }

  protected lessonLabel(status: string): string {
    if (status === 'completed') {
      return 'Review';
    }
    if (status === 'in_progress') {
      return 'Continue';
    }
    return 'Start';
  }

  private async load(): Promise<void> {
    const profile = this.session.profile();
    if (!profile) {
      this.ready.set(true);
      return;
    }
    try {
      const goals = await firstValueFrom(this.goals.list(profile.id));
      const cards: PathCard[] = [];
      for (const goal of goals) {
        cards.push({ goal, path: await this.latest(goal.id) });
      }
      this.cards.set(cards);
      this.ready.set(true);
    } catch (error) {
      this.error.set(this.detail(error, 'We couldn’t load your paths. Refresh the page.'));
      this.ready.set(true);
    }
  }

  private async latest(goalId: number): Promise<LearningPath | null> {
    try {
      return await firstValueFrom(this.paths.latest(goalId));
    } catch (error) {
      if (error instanceof HttpErrorResponse && error.status === 404) {
        return null;
      }
      throw error;
    }
  }

  private detail(error: unknown, fallback: string): string {
    if (error instanceof HttpErrorResponse && typeof error.error?.detail === 'string') {
      return error.error.detail;
    }
    return fallback;
  }
}
