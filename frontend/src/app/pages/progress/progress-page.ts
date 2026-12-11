import { HttpErrorResponse } from '@angular/common/http';
import { Component, computed, inject, signal } from '@angular/core';
import { RouterLink } from '@angular/router';
import { firstValueFrom } from 'rxjs';

import { Notice } from '../../components/notice/notice';
import { Spinner } from '../../components/spinner/spinner';
import { Goal } from '../../services/goal/goal.models';
import { GoalService } from '../../services/goal/goal.service';
import { PathProgress } from '../../services/path/path.models';
import { PathService } from '../../services/path/path.service';
import { SessionService } from '../../services/session/session.service';

interface ProgressCard {
  goal: Goal;
  pathId: number | null;
  progress: PathProgress | null;
}

@Component({
  selector: 'app-progress-page',
  imports: [Notice, RouterLink, Spinner],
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

  protected readonly overall = computed(() => {
    const active = this.cards()
      .map((card) => card.progress)
      .filter((p): p is PathProgress => p !== null);
    if (active.length === 0) {
      return null;
    }
    const lessonsLearned = active.reduce((sum, p) => sum + p.lessons_learned, 0);
    const lessonsTotal = active.reduce((sum, p) => sum + p.lessons_total, 0);
    const stepsDone = active.reduce((sum, p) => sum + p.completed, 0);
    const stepsTotal = active.reduce((sum, p) => sum + p.total, 0);
    const percent = lessonsTotal > 0 ? Math.round((lessonsLearned / lessonsTotal) * 100) : 0;
    return {
      percent,
      lessonsLearned,
      lessonsTotal,
      stepsDone,
      stepsTotal,
      goalsCount: active.length,
    };
  });

  protected ratioPercent(done: number, total: number): number {
    if (total <= 0) {
      return 0;
    }
    return Math.min(100, Math.max(0, Math.round((done / total) * 100)));
  }

  protected ringOffset(percent: number): number {
    const circumference = 2 * Math.PI * 36;
    const clamped = Math.min(100, Math.max(0, percent));
    return circumference - (clamped / 100) * circumference;
  }

  constructor() {
    void this.load();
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
