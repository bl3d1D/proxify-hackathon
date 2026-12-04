import { HttpErrorResponse } from '@angular/common/http';
import { Component, computed, inject, linkedSignal, signal } from '@angular/core';
import { firstValueFrom } from 'rxjs';

import { Button } from '../../components/button/button';
import { Card } from '../../components/card/card';
import { Field } from '../../components/field/field';
import { Notice } from '../../components/notice/notice';
import { Steps } from '../../components/steps/steps';
import { GapAnalysis, GapItem, Goal, GoalKind, GoalSkillWrite } from '../../services/goal/goal.models';
import { GoalService } from '../../services/goal/goal.service';
import {
  CatalogSkill,
  PROFICIENCIES,
  Proficiency,
  Profile,
  SkillPreset,
} from '../../services/profile/profile.models';
import { ProfileService } from '../../services/profile/profile.service';
import { SessionService } from '../../services/session/session.service';

interface HeldDraft {
  rowId: number | null;
  skillId: number | null;
  customName: string | null;
  label: string;
  proficiency: Proficiency;
  years: number;
}

interface TargetDraft {
  skillId: number | null;
  customName: string | null;
  name: string;
  required: Proficiency;
}

@Component({
  selector: 'app-goal-page',
  imports: [Button, Card, Field, Notice, Steps],
  templateUrl: './goal-page.html',
  styleUrl: './goal-page.css',
})
export class GoalPage {
  private readonly goals = inject(GoalService);
  private readonly profiles = inject(ProfileService);
  private readonly session = inject(SessionService);

  protected readonly stepLabels = ['Current stack', 'What you want'];
  protected readonly proficiencies = PROFICIENCIES;
  protected readonly presets = this.session.presets;
  protected readonly step = signal(0);
  protected readonly furthest = signal(0);
  protected readonly heldQuery = signal('');
  protected readonly goalQuery = signal('');
  protected readonly gapQuery = signal('');
  protected readonly customHeld = signal('');
  protected readonly customExtra = signal('');
  protected readonly stackPresetId = signal<string | null>(null);
  protected readonly stackTargets = signal<TargetDraft[]>([]);
  protected readonly extraTargets = signal<TargetDraft[]>([]);
  protected readonly goalId = signal<number | null>(null);
  protected readonly storedKind = signal<GoalKind>('project');
  protected readonly analysis = signal<GapAnalysis | null>(null);
  protected readonly edited = signal(false);
  protected readonly busy = signal(false);
  protected readonly error = signal<string | null>(null);
  protected readonly notice = linkedSignal(() => this.session.notice());
  protected readonly held = linkedSignal(() =>
    (this.session.profile()?.skills ?? []).map((skill) => this.toHeld(skill)),
  );

  protected readonly heldResults = computed(() => this.matchCatalog(this.heldQuery()));
  protected readonly goalResults = computed(() => this.matchCatalog(this.goalQuery()));
  protected readonly gapResults = computed(() => {
    const taken = new Set(this.includedSkillIds());
    return this.matchCatalog(this.gapQuery()).filter((skill) => !taken.has(skill.id));
  });

  protected readonly canSave = computed(
    () => !this.busy() && this.session.profile() !== null && this.stackTargets().length > 0,
  );
  protected readonly shownGap = computed(() => (this.edited() ? null : this.analysis()));

  constructor() {
    void this.load();
  }

  protected goTo(index: number): void {
    if (index > this.furthest()) {
      return;
    }
    this.step.set(index);
  }

  protected next(): void {
    this.step.set(1);
    this.furthest.set(1);
  }

  protected parentName(skillId: number | null): string | null {
    if (skillId === null) {
      return 'Not in the catalog';
    }
    const skill = this.session.catalog().find((item) => item.id === skillId);
    if (!skill?.parent_id) {
      return null;
    }
    return this.session.catalog().find((item) => item.id === skill.parent_id)?.name ?? null;
  }

  protected heldAlready(skillId: number): boolean {
    return this.held().some((draft) => draft.skillId === skillId);
  }

  protected inStack(skillId: number): boolean {
    return this.stackTargets().some((target) => target.skillId === skillId);
  }

  protected inExtra(skillId: number): boolean {
    return this.extraTargets().some((target) => target.skillId === skillId);
  }

  protected addHeldPreset(preset: SkillPreset): void {
    for (const skillId of preset.skill_ids) {
      const skill = this.session.catalog().find((item) => item.id === skillId);
      if (skill) {
        this.addHeld(skill);
      }
    }
  }

  protected addHeld(skill: CatalogSkill): void {
    if (this.heldAlready(skill.id)) {
      return;
    }
    this.held.update((drafts) => [
      ...drafts,
      {
        rowId: null,
        skillId: skill.id,
        customName: null,
        label: skill.name,
        proficiency: 'intermediate',
        years: 1,
      },
    ]);
    this.markEdited();
  }

  protected addCustomHeld(): void {
    const name = this.customHeld().trim();
    if (!name) {
      return;
    }
    if (this.held().some((draft) => draft.customName?.toLowerCase() === name.toLowerCase())) {
      this.error.set('That skill is already on your current stack.');
      return;
    }
    this.held.update((drafts) => [
      ...drafts,
      {
        rowId: null,
        skillId: null,
        customName: name,
        label: name,
        proficiency: 'intermediate',
        years: 0,
      },
    ]);
    this.customHeld.set('');
    this.markEdited();
  }

  protected setHeldLevel(index: number, proficiency: Proficiency): void {
    this.held.update((drafts) =>
      drafts.map((draft, draftIndex) => (draftIndex === index ? { ...draft, proficiency } : draft)),
    );
    this.markEdited();
  }

  protected removeHeld(index: number): void {
    this.held.update((drafts) => drafts.filter((_, draftIndex) => draftIndex !== index));
    this.markEdited();
  }

  protected useStackPreset(preset: SkillPreset): void {
    const skills = preset.skill_ids.flatMap((skillId) => {
      const skill = this.session.catalog().find((item) => item.id === skillId);
      return skill ? [skill] : [];
    });
    this.stackPresetId.set(preset.id);
    this.stackTargets.set(skills.map((skill) => this.toTarget(skill)));
    this.extraTargets.update((targets) =>
      targets.filter((target) => target.skillId === null || !preset.skill_ids.includes(target.skillId)),
    );
    this.markEdited();
  }

  protected addToStack(skill: CatalogSkill): void {
    if (this.inStack(skill.id)) {
      return;
    }
    this.extraTargets.update((targets) => targets.filter((target) => target.skillId !== skill.id));
    this.stackTargets.update((targets) => [...targets, this.toTarget(skill)]);
    const preset = this.session.presets().find((item) => item.id === this.stackPresetId());
    if (!preset || !preset.skill_ids.includes(skill.id)) {
      this.stackPresetId.set(null);
    }
    this.markEdited();
  }

  protected addExtra(skill: CatalogSkill): void {
    if (this.inExtra(skill.id) || this.inStack(skill.id)) {
      return;
    }
    this.extraTargets.update((targets) => [...targets, this.toTarget(skill)]);
    this.markEdited();
  }

  protected addCustomExtra(): void {
    const name = this.customExtra().trim();
    if (!name) {
      return;
    }
    if (this.extraTargets().some((target) => target.customName?.toLowerCase() === name.toLowerCase())) {
      this.error.set('That skill is already on the list.');
      return;
    }
    this.extraTargets.update((targets) => [
      ...targets,
      { skillId: null, customName: name, name, required: 'beginner' },
    ]);
    this.customExtra.set('');
    this.markEdited();
  }

  protected setRequired(list: 'stack' | 'extra', index: number, value: Proficiency): void {
    const update = (targets: TargetDraft[]) =>
      targets.map((target, targetIndex) =>
        targetIndex === index ? { ...target, required: value } : target,
      );
    if (list === 'stack') {
      this.stackTargets.update(update);
    } else {
      this.extraTargets.update(update);
    }
    this.markEdited();
  }

  protected removeStack(index: number): void {
    this.stackTargets.update((targets) => targets.filter((_, targetIndex) => targetIndex !== index));
    this.stackPresetId.set(null);
    this.markEdited();
  }

  protected removeExtra(index: number): void {
    this.extraTargets.update((targets) => targets.filter((_, targetIndex) => targetIndex !== index));
    this.markEdited();
  }

  protected async save(): Promise<void> {
    const profileId = this.session.profile()?.id;
    if (!this.canSave() || profileId === undefined) {
      return;
    }
    this.busy.set(true);
    this.error.set(null);
    try {
      await this.syncHeld(profileId);
      const fresh = await firstValueFrom(this.profiles.getProfile(profileId));
      this.session.setProfile(fresh);
      await this.saveGoal(profileId);
      this.edited.set(false);
      this.notice.set('Saved. This is the gap between the stack you use and the one you want.');
      setTimeout(() => document.getElementById('gap')?.scrollIntoView({ block: 'start' }));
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
      this.gapQuery.set('');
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

  private markEdited(): void {
    this.edited.set(true);
    this.error.set(null);
    this.notice.set(null);
  }

  private matchCatalog(term: string): CatalogSkill[] {
    const query = term.trim().toLowerCase();
    if (query.length === 0) {
      return [];
    }
    return this.session
      .catalog()
      .filter((skill) => skill.name.toLowerCase().includes(query))
      .slice(0, 8);
  }

  private toHeld(skill: Profile['skills'][number]): HeldDraft {
    return {
      rowId: skill.id,
      skillId: skill.skill_id,
      customName: skill.custom_name,
      label: skill.skill_name ?? skill.custom_name ?? 'Skill',
      proficiency: skill.proficiency,
      years: skill.years_experience,
    };
  }

  private toTarget(skill: CatalogSkill): TargetDraft {
    return { skillId: skill.id, customName: null, name: skill.name, required: 'beginner' };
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

  private goalSkillWrites(): GoalSkillWrite[] {
    return [...this.stackTargets(), ...this.extraTargets()].map((target) => ({
      skill_id: target.skillId,
      custom_name: target.customName,
      required_proficiency: target.required,
    }));
  }

  private goalTitle(): string {
    const presetId = this.stackPresetId();
    const preset = this.session.presets().find((item) => item.id === presetId);
    if (preset) {
      return `Learn ${preset.name}`.slice(0, 120);
    }
    const names = this.stackTargets().map((target) => target.name);
    if (names.length <= 1) {
      return `Learn ${names[0] ?? 'a new stack'}`.slice(0, 120);
    }
    return `Learn ${names[0]} and ${names.length - 1} more`.slice(0, 120);
  }

  private goalDescription(): string {
    const presetId = this.stackPresetId();
    if (presetId) {
      return `stack:preset:${presetId}`;
    }
    const ids = this.stackTargets().flatMap((target) => (target.skillId === null ? [] : [target.skillId]));
    return `stack:ids:${ids.join(',')}`;
  }

  private async syncHeld(profileId: number): Promise<void> {
    const drafts = this.held();
    const kept = new Set(drafts.flatMap((draft) => (draft.rowId === null ? [] : [draft.rowId])));
    for (const rowId of this.session.profile()?.skills.map((skill) => skill.id) ?? []) {
      if (!kept.has(rowId)) {
        await firstValueFrom(this.profiles.deleteSkill(profileId, rowId));
      }
    }
    for (const draft of drafts) {
      if (draft.rowId === null) {
        await firstValueFrom(
          this.profiles.addSkill(profileId, {
            skill_id: draft.skillId,
            custom_name: draft.customName,
            proficiency: draft.proficiency,
            years_experience: draft.years,
          }),
        );
      } else {
        await firstValueFrom(
          this.profiles.updateSkill(profileId, draft.rowId, {
            proficiency: draft.proficiency,
            years_experience: draft.years,
          }),
        );
      }
    }
  }

  private async saveGoal(profileId: number): Promise<void> {
    const skills = this.goalSkillWrites();
    const kind: GoalKind = skills.length === 1 && skills[0].skill_id !== null ? 'stack' : 'project';
    const body = { title: this.goalTitle(), kind, description: this.goalDescription() };
    let goalId = this.goalId();
    if (goalId === null) {
      const created = await firstValueFrom(this.goals.create(profileId, { ...body, skills }));
      goalId = created.id;
      this.goalId.set(goalId);
    } else if (kind === 'project' && this.storedKind() === 'stack') {
      await firstValueFrom(this.goals.update(goalId, body));
      await firstValueFrom(this.goals.replaceSkills(goalId, skills));
    } else if (kind === 'stack' && this.storedKind() === 'project') {
      await firstValueFrom(this.goals.replaceSkills(goalId, skills));
      await firstValueFrom(this.goals.update(goalId, body));
    } else {
      await firstValueFrom(this.goals.update(goalId, body));
      await firstValueFrom(this.goals.replaceSkills(goalId, skills));
    }
    this.storedKind.set(kind);
    this.analysis.set(await firstValueFrom(this.goals.analyze(goalId)));
  }

  private async load(): Promise<void> {
    const profileId = this.session.profile()?.id;
    if (profileId === undefined) {
      return;
    }
    try {
      const goals = await firstValueFrom(this.goals.list(profileId));
      const goal = goals[0];
      if (!goal || this.edited()) {
        return;
      }
      this.applyGoal(goal);
      this.furthest.set(1);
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
    this.storedKind.set(goal.kind);
    const marker = this.readMarker(goal.description);
    this.stackPresetId.set(marker.presetId);
    const preset = this.session.presets().find((item) => item.id === marker.presetId);
    const stackIds = preset
      ? new Set(preset.skill_ids)
      : marker.stackIds
        ? new Set(marker.stackIds)
        : null;
    const stack: TargetDraft[] = [];
    const extra: TargetDraft[] = [];
    for (const skill of goal.skills) {
      const draft: TargetDraft = {
        skillId: skill.skill_id,
        customName: skill.custom_name,
        name: skill.name,
        required: skill.required_proficiency,
      };
      const inStack =
        stackIds === null ? skill.skill_id !== null : skill.skill_id !== null && stackIds.has(skill.skill_id);
      (inStack ? stack : extra).push(draft);
    }
    this.stackTargets.set(stack);
    this.extraTargets.set(extra);
  }

  private readMarker(description: string): { presetId: string | null; stackIds: number[] | null } {
    if (description.startsWith('stack:preset:')) {
      return { presetId: description.slice('stack:preset:'.length), stackIds: null };
    }
    if (description.startsWith('stack:ids:')) {
      const stackIds = description
        .slice('stack:ids:'.length)
        .split(',')
        .map((part) => Number(part))
        .filter((skillId) => Number.isInteger(skillId));
      return { presetId: null, stackIds };
    }
    return { presetId: null, stackIds: null };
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
