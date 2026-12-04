import { HttpErrorResponse } from '@angular/common/http';
import { Component, computed, inject, signal } from '@angular/core';
import { firstValueFrom } from 'rxjs';

import { Button } from '../../components/button/button';
import { Card } from '../../components/card/card';
import { Field } from '../../components/field/field';
import { Notice } from '../../components/notice/notice';
import { GapAnalysis, GapItem, Goal, GoalKind } from '../../services/goal/goal.models';
import { GoalService } from '../../services/goal/goal.service';
import { CatalogSkill, PROFICIENCIES, Proficiency } from '../../services/profile/profile.models';
import { SessionService } from '../../services/session/session.service';

interface TargetDraft {
  skillId: number | null;
  customName: string | null;
  name: string;
  required: Proficiency;
}

@Component({
  selector: 'app-goal-page',
  imports: [Button, Card, Field, Notice],
  templateUrl: './goal-page.html',
  styleUrl: './goal-page.css',
})
export class GoalPage {
  private readonly goals = inject(GoalService);
  private readonly session = inject(SessionService);

  protected readonly proficiencies = PROFICIENCIES;
  protected readonly kind = signal<GoalKind>('stack');
  protected readonly title = signal('');
  protected readonly description = signal('');
  protected readonly targets = signal<TargetDraft[]>([]);
  protected readonly customName = signal('');
  protected readonly query = signal('');
  protected readonly goalId = signal<number | null>(null);
  protected readonly analysis = signal<GapAnalysis | null>(null);
  protected readonly busy = signal(false);
  protected readonly error = signal<string | null>(null);

  protected readonly searchResults = computed(() => {
    const term = this.query().trim().toLowerCase();
    if (term.length === 0) {
      return [];
    }
    return this.session
      .catalog()
      .filter((skill) => skill.name.toLowerCase().includes(term))
      .slice(0, 8);
  });

  protected readonly addableResults = computed(() => {
    const taken = new Set(this.includedSkillIds());
    return this.searchResults().filter((skill) => !taken.has(skill.id));
  });

  protected readonly canSave = computed(() => {
    if (this.busy() || this.title().trim().length === 0 || this.targets().length === 0) {
      return false;
    }
    if (this.kind() === 'stack') {
      return this.targets().length === 1 && this.targets()[0].skillId !== null;
    }
    return true;
  });

  constructor() {
    void this.load();
  }

  protected setKind(kind: GoalKind): void {
    this.kind.set(kind);
    this.error.set(null);
    if (kind === 'stack') {
      const catalog = this.targets().find((target) => target.skillId !== null);
      this.targets.set(catalog ? [catalog] : []);
    }
  }

  protected addCatalogSkill(skill: CatalogSkill): void {
    if (this.targets().some((target) => target.skillId === skill.id)) {
      return;
    }
    const draft: TargetDraft = {
      skillId: skill.id,
      customName: null,
      name: skill.name,
      required: 'beginner',
    };
    this.targets.update((targets) => (this.kind() === 'stack' ? [draft] : [...targets, draft]));
    this.error.set(null);
  }

  protected addCustom(): void {
    const name = this.customName().trim();
    if (!name || this.kind() === 'stack') {
      return;
    }
    if (this.targets().some((target) => target.customName?.toLowerCase() === name.toLowerCase())) {
      this.error.set('That custom skill is already on the goal.');
      return;
    }
    this.targets.update((targets) => [
      ...targets,
      { skillId: null, customName: name, name, required: 'beginner' },
    ]);
    this.customName.set('');
    this.error.set(null);
  }

  protected setRequired(index: number, value: Proficiency): void {
    this.targets.update((targets) =>
      targets.map((target, targetIndex) =>
        targetIndex === index ? { ...target, required: value } : target,
      ),
    );
  }

  protected removeTarget(index: number): void {
    this.targets.update((targets) => targets.filter((_, targetIndex) => targetIndex !== index));
  }

  protected async save(): Promise<void> {
    const profileId = this.session.profile()?.id;
    if (!this.canSave() || profileId === undefined) {
      return;
    }
    this.busy.set(true);
    this.error.set(null);
    const skills = this.targets().map((target) => ({
      skill_id: target.skillId,
      custom_name: target.customName,
      required_proficiency: target.required,
    }));
    const body = {
      title: this.title().trim(),
      kind: this.kind(),
      description: this.description().trim(),
    };
    try {
      let goalId = this.goalId();
      if (goalId === null) {
        const created = await firstValueFrom(
          this.goals.create(profileId, { ...body, skills }),
        );
        goalId = created.id;
        this.goalId.set(goalId);
      } else {
        await firstValueFrom(this.goals.update(goalId, body));
        await firstValueFrom(this.goals.replaceSkills(goalId, skills));
      }
      this.analysis.set(await firstValueFrom(this.goals.analyze(goalId)));
    } catch (error) {
      this.error.set(this.readError(error));
    } finally {
      this.busy.set(false);
    }
  }

  protected async removeGapSkill(skillId: number): Promise<void> {
    const analysis = this.analysis();
    if (!analysis) {
      return;
    }
    this.busy.set(true);
    this.error.set(null);
    try {
      this.analysis.set(await firstValueFrom(this.goals.removeSkill(analysis.id, skillId)));
    } catch (error) {
      this.error.set(this.readError(error));
    } finally {
      this.busy.set(false);
    }
  }

  protected async addGapSkill(skill: CatalogSkill): Promise<void> {
    const analysis = this.analysis();
    if (!analysis) {
      return;
    }
    this.busy.set(true);
    this.error.set(null);
    try {
      this.analysis.set(await firstValueFrom(this.goals.addSkill(analysis.id, skill.id)));
    } catch (error) {
      this.error.set(this.readError(error));
    } finally {
      this.busy.set(false);
    }
  }

  protected transferLabel(transfer: string): string {
    switch (transfer) {
      case 'prerequisite':
        return 'Prerequisite';
      case 'direct_foundation':
        return 'Direct foundation';
      case 'partial':
        return 'Partial';
      case 'related':
        return 'Related';
      case 'unrelated':
        return 'Unrelated';
      case 'refresh':
        return 'Refresh';
      case 'skip':
        return 'Already covered';
      case 'added':
        return 'Added';
      default:
        return transfer;
    }
  }

  protected trackItem(item: GapItem): string {
    return item.skill_id === null ? `custom:${item.name}` : String(item.skill_id);
  }

  private includedSkillIds(): number[] {
    const gap = this.analysis();
    if (!gap) {
      return [];
    }
    return [...gap.missing, ...gap.refresh, ...gap.skip, ...gap.transferable, ...gap.unrelated]
      .map((item) => item.skill_id)
      .filter((skillId): skillId is number => skillId !== null);
  }

  private async load(): Promise<void> {
    const profileId = this.session.profile()?.id;
    if (profileId === undefined) {
      return;
    }
    try {
      const goals = await firstValueFrom(this.goals.list(profileId));
      const goal = goals[0];
      if (!goal) {
        return;
      }
      this.applyGoal(goal);
      try {
        this.analysis.set(await firstValueFrom(this.goals.latest(goal.id)));
      } catch (error) {
        if (!(error instanceof HttpErrorResponse) || error.status !== 404) {
          this.error.set(this.readError(error));
        }
      }
    } catch (error) {
      this.error.set(this.readError(error));
    }
  }

  private applyGoal(goal: Goal): void {
    this.goalId.set(goal.id);
    this.kind.set(goal.kind);
    this.title.set(goal.title);
    this.description.set(goal.description);
    this.targets.set(
      goal.skills.map((skill) => ({
        skillId: skill.skill_id,
        customName: skill.custom_name,
        name: skill.name,
        required: skill.required_proficiency,
      })),
    );
  }

  private readError(error: unknown): string {
    if (error instanceof HttpErrorResponse) {
      const detail = error.error?.detail;
      if (typeof detail === 'string') {
        return detail;
      }
      if (error.status === 0) {
        return 'The API is not reachable.';
      }
    }
    return 'The goal could not be saved.';
  }
}
