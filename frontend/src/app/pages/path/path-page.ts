import { HttpErrorResponse } from '@angular/common/http';
import { Component, inject, signal } from '@angular/core';
import { Router } from '@angular/router';
import { firstValueFrom } from 'rxjs';

import { Button } from '../../components/button/button';
import { Card } from '../../components/card/card';
import { Icon } from '../../components/icon/icon';
import { Notice } from '../../components/notice/notice';
import { Spinner } from '../../components/spinner/spinner';
import { NotesPage } from '../notes/notes-page';
import { Goal } from '../../services/goal/goal.models';
import { GoalService } from '../../services/goal/goal.service';
import { NoteService } from '../../services/note/note.service';
import {
  hoursLabel,
  LearningPath,
  LearningStep,
  statusLabel,
} from '../../services/path/path.models';
import { PathService } from '../../services/path/path.service';
import { SessionService } from '../../services/session/session.service';

interface PathCard {
  goal: Goal;
  path: LearningPath | null;
}

@Component({
  selector: 'app-path-page',
  imports: [Button, Card, Icon, NotesPage, Notice, Spinner],
  templateUrl: './path-page.html',
  styleUrl: './path-page.css',
})
export class PathPage {
  private readonly goals = inject(GoalService);
  private readonly notesApi = inject(NoteService);
  private readonly paths = inject(PathService);
  private readonly session = inject(SessionService);
  private readonly router = inject(Router);

  protected readonly ready = signal(false);
  protected readonly cards = signal<PathCard[]>([]);
  protected readonly noteCounts = signal<Record<string, number>>({});
  protected readonly selectedNoteSkill = signal('');
  protected readonly addingPathId = signal<number | null>(null);
  protected readonly addQuery = signal('');
  protected readonly error = signal<string | null>(null);
  protected readonly busy = signal(false);
  protected readonly hoursLabel = hoursLabel;
  protected readonly statusLabel = statusLabel;

  constructor() {
    void this.load();
  }

  protected canOpen(path: LearningPath, step: LearningStep): boolean {
    if (step.status === 'completed' || step.status === 'in_progress') {
      return true;
    }
    const doneIds = new Set(
      path.steps.filter((item) => item.status === 'completed').map((item) => item.id),
    );
    return step.prerequisite_step_ids.every((id) => doneIds.has(id));
  }

  protected aiLabel(status: string): string {
    if (status === 'ready') {
      return 'AI-tailored';
    }
    return 'Scheduled';
  }

  protected async schedule(goalId: number, simulateFailure = false): Promise<void> {
    this.busy.set(true);
    this.error.set(null);
    try {
      await firstValueFrom(this.paths.create(goalId, simulateFailure));
      await this.load();
    } catch (error) {
      this.error.set(this.detail(error, 'We couldn’t save this schedule. Try again.'));
    } finally {
      this.busy.set(false);
    }
  }

  protected toggleAddSkill(pathId: number): void {
    if (this.addingPathId() === pathId) {
      this.addingPathId.set(null);
      this.addQuery.set('');
      return;
    }
    this.addingPathId.set(pathId);
    this.addQuery.set('');
    this.error.set(null);
  }

  protected addChoices(path: LearningPath): Array<{ skillId: number | null; name: string }> {
    const term = this.addQuery().trim();
    if (!term) {
      return [];
    }
    const lower = term.toLowerCase();
    const existingIds = new Set(path.steps.map((s) => s.skill_id).filter((id) => id !== null));
    const existingNames = new Set(path.steps.map((s) => s.title.toLowerCase()));
    const matches = this.session
      .catalog()
      .filter((s) => s.name.toLowerCase().includes(lower) && !existingIds.has(s.id))
      .slice(0, 6)
      .map((s) => ({ skillId: s.id as number | null, name: s.name }));
    const exact =
      this.session.catalog().some((s) => s.name.toLowerCase() === lower) || existingNames.has(lower);
    if (!exact) {
      matches.push({ skillId: null, name: term });
    }
    return matches;
  }

  protected async addSkillToPath(
    goalId: number,
    pathId: number,
    choice: { skillId: number | null; name: string },
  ): Promise<void> {
    if (this.busy()) {
      return;
    }
    this.busy.set(true);
    this.error.set(null);
    try {
      const updated = await firstValueFrom(
        this.paths.addStep(pathId, {
          skill_id: choice.skillId,
          custom_name: choice.skillId === null ? choice.name : null,
        }),
      );
      this.cards.update((list) =>
        list.map((item) => (item.goal.id === goalId ? { ...item, path: updated } : item)),
      );
      this.addQuery.set('');
      this.addingPathId.set(null);
    } catch (error) {
      this.error.set(this.detail(error, 'We couldn’t add that skill to the path.'));
    } finally {
      this.busy.set(false);
    }
  }

  protected async removeSkillFromPath(
    goalId: number,
    pathId: number,
    stepId: number,
  ): Promise<void> {
    if (this.busy()) {
      return;
    }
    this.busy.set(true);
    this.error.set(null);
    try {
      const updated = await firstValueFrom(this.paths.removeStep(pathId, stepId));
      this.cards.update((list) =>
        list.map((item) => (item.goal.id === goalId ? { ...item, path: updated } : item)),
      );
    } catch (error) {
      this.error.set(this.detail(error, 'We couldn’t remove that skill from the path.'));
    } finally {
      this.busy.set(false);
    }
  }

  protected openLessons(stepId: number): void {
    void this.router.navigate(['/learn', stepId]);
  }

  protected noteCount(skillName: string): number {
    return this.noteCounts()[skillName.trim().toLowerCase()] ?? 0;
  }

  protected jumpToNotes(skillName: string): void {
    this.selectedNoteSkill.set('');
    queueMicrotask(() => {
      this.selectedNoteSkill.set(skillName);
      document.getElementById('path-notes')?.scrollIntoView({ behavior: 'smooth', block: 'start' });
    });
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
      const [goals, notes] = await Promise.all([
        firstValueFrom(this.goals.list(profile.id)),
        firstValueFrom(this.notesApi.list()).catch(() => []),
      ]);
      const counts: Record<string, number> = {};
      for (const note of notes) {
        const key = note.skill_name.trim().toLowerCase();
        if (key) {
          counts[key] = (counts[key] ?? 0) + 1;
        }
      }
      this.noteCounts.set(counts);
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
