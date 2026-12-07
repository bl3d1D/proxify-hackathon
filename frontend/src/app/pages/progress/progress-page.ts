import { HttpErrorResponse } from '@angular/common/http';
import { Component, inject, signal } from '@angular/core';
import { RouterLink } from '@angular/router';
import { firstValueFrom } from 'rxjs';

import { Button } from '../../components/button/button';
import { Icon } from '../../components/icon/icon';
import { Spinner } from '../../components/spinner/spinner';
import { Card } from '../../components/card/card';
import { Field } from '../../components/field/field';
import { Notice } from '../../components/notice/notice';
import { Goal } from '../../services/goal/goal.models';
import { GoalService } from '../../services/goal/goal.service';
import {
  dayLabel,
  hoursLabel,
  PathProgress,
  todayInTirane,
  whenLabel,
} from '../../services/path/path.models';
import { PathService } from '../../services/path/path.service';
import { SessionService } from '../../services/session/session.service';

interface ProgressCard {
  goal: Goal;
  pathId: number | null;
  progress: PathProgress | null;
  hours: string;
  missed: string;
}

@Component({
  selector: 'app-progress-page',
  imports: [Button, Card, Field, Icon, Notice, RouterLink, Spinner],
  templateUrl: './progress-page.html',
  styleUrl: './progress-page.css',
})
export class ProgressPage {
  private readonly goals = inject(GoalService);
  private readonly paths = inject(PathService);
  private readonly session = inject(SessionService);

  protected readonly ready = signal(false);
  protected readonly cards = signal<ProgressCard[]>([]);
  protected readonly error = signal<string | null>(null);
  protected readonly notice = signal<string | null>(null);
  protected readonly busyId = signal<number | null>(null);
  protected readonly dayLabel = dayLabel;
  protected readonly hoursLabel = hoursLabel;
  protected readonly whenLabel = whenLabel;

  constructor() {
    void this.load();
  }

  protected canMove(card: ProgressCard): boolean {
    const hours = Number(card.hours);
    const missed = Number(card.missed);
    return (
      this.busyId() === null &&
      Number.isFinite(hours) &&
      hours >= 0.5 &&
      hours <= 40 &&
      Number.isInteger(missed) &&
      missed >= 0 &&
      missed <= 60
    );
  }

  protected setHours(goalId: number, value: string): void {
    this.patch(goalId, { hours: value });
  }

  protected setMissed(goalId: number, value: string): void {
    this.patch(goalId, { missed: value });
  }

  protected async move(card: ProgressCard): Promise<void> {
    if (!card.pathId || !this.canMove(card)) {
      return;
    }
    this.busyId.set(card.pathId);
    this.error.set(null);
    this.notice.set(null);
    try {
      const weekly = Math.round(Number(card.hours) * 60);
      const path = await firstValueFrom(
        this.paths.reschedule(card.pathId, {
          weekly_minutes: weekly,
          as_of: todayInTirane(),
          missed_days: Number(card.missed),
        }),
      );
      const profile = this.session.profile();
      if (profile) {
        this.session.setProfile({ ...profile, weekly_minutes: path.weekly_minutes });
      }
      const progress = await firstValueFrom(this.paths.progress(path.id));
      this.cards.update((cards) =>
        cards.map((item) =>
          item.goal.id === card.goal.id
            ? { ...item, progress, hours: String(path.weekly_minutes / 60) }
            : item,
        ),
      );
      this.notice.set('Remaining steps moved. Settings now uses these hours.');
    } catch (error) {
      this.error.set(this.detail(error, 'We couldn’t move the remaining steps. Try again.'));
    } finally {
      this.busyId.set(null);
    }
  }

  private patch(goalId: number, change: Partial<ProgressCard>): void {
    this.cards.update((cards) =>
      cards.map((card) => (card.goal.id === goalId ? { ...card, ...change } : card)),
    );
    this.error.set(null);
    this.notice.set(null);
  }

  private async load(): Promise<void> {
    const profile = this.session.profile();
    if (!profile) {
      this.ready.set(true);
      return;
    }
    try {
      const goals = await firstValueFrom(this.goals.list(profile.id));
      const cards: ProgressCard[] = [];
      for (const goal of goals) {
        const path = await this.latest(goal.id);
        const progress = path ? await firstValueFrom(this.paths.progress(path.id)) : null;
        cards.push({
          goal,
          pathId: path?.id ?? null,
          progress,
          hours: String((path?.weekly_minutes ?? profile.weekly_minutes) / 60),
          missed: '0',
        });
      }
      this.cards.set(cards);
      this.ready.set(true);
    } catch (error) {
      this.error.set(this.detail(error, 'We couldn’t load progress. Refresh the page.'));
      this.ready.set(true);
    }
  }

  private async latest(goalId: number) {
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
