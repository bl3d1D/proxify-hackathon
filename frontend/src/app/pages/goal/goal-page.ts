import { HttpErrorResponse } from '@angular/common/http';
import { Component, computed, inject, linkedSignal, signal } from '@angular/core';
import { firstValueFrom } from 'rxjs';

import { Button } from '../../components/button/button';
import { Icon } from '../../components/icon/icon';
import { Card } from '../../components/card/card';
import { Field } from '../../components/field/field';
import { Notice } from '../../components/notice/notice';
import { GoalTable } from '../../components/goal-table/goal-table';
import { MapSkill, MapStop } from '../../components/skill-map/skill-map';
import { Spinner } from '../../components/spinner/spinner';
import {
  GapAnalysis,
  GoalKind,
  GoalSkillWrite,
  StartingSkill,
  StartingSkillWrite,
  UpskillSuggestion,
} from '../../services/goal/goal.models';
import { GoalService } from '../../services/goal/goal.service';
import { PathService } from '../../services/path/path.service';
import {
  CatalogSkill,
  nextProficiency,
  PROFICIENCIES,
  Proficiency,
  proficiencyLabel,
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

interface SkillChoice {
  skillId: number | null;
  name: string;
  create: boolean;
}

interface SavedPath {
  title: string;
  starts: MapSkill[];
  analysis: GapAnalysis;
}

@Component({
  selector: 'app-goal-page',
  imports: [Button, Card, Field, GoalTable, Icon, Notice, Spinner],
  templateUrl: './goal-page.html',
  styleUrl: './goal-page.css',
})
export class GoalPage {
  private readonly goals = inject(GoalService);
  private readonly pathApi = inject(PathService);
  private readonly profiles = inject(ProfileService);
  private readonly session = inject(SessionService);

  protected readonly stepLabels = ['Your skills', 'Skills to learn'];
  protected readonly editingSkillsOnly = signal(false);
  protected readonly proficiencies = PROFICIENCIES;
  protected readonly proficiencyLabel = proficiencyLabel;
  protected readonly ready = signal(false);
  protected readonly drafting = signal(false);
  protected readonly paths = signal<SavedPath[]>([]);
  protected readonly upskills = signal<UpskillSuggestion[]>([]);
  protected readonly upskillTargets = signal<Record<string, Proficiency>>({});
  protected readonly step = signal(0);
  protected readonly furthest = signal(0);
  protected readonly heldQuery = signal('');
  protected readonly goalQuery = signal('');
  protected readonly goalTitleInput = signal('');
  protected readonly skillBusy = signal(false);
  protected readonly stackTargets = signal<TargetDraft[]>([]);
  protected readonly extraTargets = signal<TargetDraft[]>([]);
  protected readonly edited = signal(false);
  protected readonly busy = signal(false);
  protected readonly error = signal<string | null>(null);
  protected readonly notice = linkedSignal(() => this.session.notice());
  protected readonly held = signal<HeldDraft[]>([]);

  protected readonly heldChoices = computed(() => this.choices(this.heldQuery()));
  protected readonly goalChoices = computed(() => this.choices(this.goalQuery()));
  protected readonly heldToUpskill = computed(() =>
    this.held().filter((draft) => draft.proficiency !== 'expert'),
  );

  protected readonly canSave = computed(
    () =>
      !this.busy() &&
      this.session.profile() !== null &&
      (this.goalTitleInput().trim().length >= 3 || this.stackTargets().length > 0),
  );
  protected readonly reachable = computed(() => (this.held().length === 0 ? 0 : this.furthest()));
  protected readonly goalRows = computed(() =>
    this.paths().map((path) => ({
      id: path.analysis.goal_id,
      title: path.title,
      starts: path.starts.map((skill) => skill.name),
      stops: this.stopsFor(path),
    })),
  );

  constructor() {
    void this.load();
  }

  protected goTo(index: number): void {
    if (index > this.reachable()) {
      return;
    }
    this.step.set(index);
  }

  protected startNewGoal(): void {
    const profileSkills = this.profileHeldDrafts();
    this.editingSkillsOnly.set(false);
    this.drafting.set(true);
    this.held.set(profileSkills);
    this.step.set(1);
    this.furthest.set(1);
    this.goalTitleInput.set('');
    this.stackTargets.set([]);
    this.extraTargets.set([]);
    this.heldQuery.set('');
    this.goalQuery.set('');
    this.error.set(null);
    this.notice.set(null);
  }

  protected editProfileSkills(): void {
    this.editingSkillsOnly.set(true);
    this.drafting.set(true);
    this.held.set(this.profileHeldDrafts());
    this.step.set(0);
    this.furthest.set(0);
    this.heldQuery.set('');
    this.error.set(null);
    this.notice.set(null);
  }

  protected cancel(): void {
    if (this.paths().length === 0 && !this.editingSkillsOnly()) {
      return;
    }
    this.editingSkillsOnly.set(false);
    this.held.set(this.profileHeldDrafts());
    this.stackTargets.set([]);
    this.extraTargets.set([]);
    this.heldQuery.set('');
    this.goalQuery.set('');
    this.step.set(0);
    this.error.set(null);
    this.notice.set(null);
    this.edited.set(false);
    this.drafting.set(false);
  }

  protected async next(): Promise<void> {
    if (this.held().length === 0 || this.busy()) {
      return;
    }
    const ok = await this.syncProfileSkills();
    if (!ok) {
      return;
    }
    if (this.editingSkillsOnly()) {
      this.editingSkillsOnly.set(false);
      this.drafting.set(false);
      this.edited.set(false);
      this.notice.set('Your profile skills were saved.');
      return;
    }
    this.step.set(1);
    this.furthest.set(1);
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

  protected async pickHeld(choice: SkillChoice): Promise<void> {
    const profile = this.session.profile();
    if (!profile || this.skillBusy()) {
      return;
    }
    if (choice.skillId !== null && this.heldAlready(choice.skillId)) {
      return;
    }
    if (
      choice.skillId === null &&
      this.held().some((d) => d.customName?.toLowerCase() === choice.name.trim().toLowerCase())
    ) {
      this.error.set('You already added that skill.');
      return;
    }
    this.skillBusy.set(true);
    this.error.set(null);
    try {
      await firstValueFrom(
        this.profiles.addSkill(profile.id, {
          skill_id: choice.skillId,
          custom_name: choice.skillId === null ? choice.name.trim() : null,
          proficiency: 'intermediate',
          years_experience: 1,
        }),
      );
      const refreshed = await firstValueFrom(this.profiles.getProfile(profile.id));
      this.session.setProfile(refreshed);
      this.held.set(this.profileHeldDrafts());
      this.heldQuery.set('');
      await this.refreshUpskills(profile.id);
    } catch (error) {
      this.error.set(this.readError(error));
    } finally {
      this.skillBusy.set(false);
    }
  }

  protected pickGoal(choice: SkillChoice, list: 'stack' | 'extra'): void {
    if (choice.skillId === null) {
      this.addNamedTarget(list, choice.name);
      return;
    }
    const skill = this.session.catalog().find((item) => item.id === choice.skillId);
    if (!skill) {
      return;
    }
    if (list === 'stack') {
      this.addToStack(skill);
    } else {
      this.addExtra(skill);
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

  private addNamedHeld(name: string): void {
    const label = name.trim();
    if (!label) {
      return;
    }
    if (this.held().some((draft) => draft.customName?.toLowerCase() === label.toLowerCase())) {
      this.error.set('You already added that skill.');
      return;
    }
    this.held.update((drafts) => [
      ...drafts,
      {
        rowId: null,
        skillId: null,
        customName: label,
        label,
        proficiency: 'intermediate',
        years: 0,
      },
    ]);
    this.heldQuery.set('');
    this.markEdited();
  }

  protected async setHeldLevel(index: number, proficiency: Proficiency): Promise<void> {
    const profile = this.session.profile();
    const draft = this.held()[index];
    if (!profile || !draft || draft.rowId === null || this.skillBusy()) {
      return;
    }
    this.skillBusy.set(true);
    this.error.set(null);
    try {
      await firstValueFrom(
        this.profiles.updateSkill(profile.id, draft.rowId, {
          proficiency,
          years_experience: draft.years,
        }),
      );
      const refreshed = await firstValueFrom(this.profiles.getProfile(profile.id));
      this.session.setProfile(refreshed);
      this.held.set(this.profileHeldDrafts());
      await this.refreshUpskills(profile.id);
    } catch (error) {
      this.error.set(this.readError(error));
    } finally {
      this.skillBusy.set(false);
    }
  }

  protected async removeHeld(index: number): Promise<void> {
    const profile = this.session.profile();
    const draft = this.held()[index];
    if (!profile || !draft || draft.rowId === null || this.skillBusy()) {
      return;
    }
    this.skillBusy.set(true);
    this.error.set(null);
    try {
      await firstValueFrom(this.profiles.removeSkill(profile.id, draft.rowId));
      const refreshed = await firstValueFrom(this.profiles.getProfile(profile.id));
      this.session.setProfile(refreshed);
      this.held.set(this.profileHeldDrafts());
      await this.refreshUpskills(profile.id);
    } catch (error) {
      this.error.set(this.readError(error));
    } finally {
      this.skillBusy.set(false);
    }
  }

  protected addToStack(skill: CatalogSkill): void {
    if (this.inStack(skill.id)) {
      return;
    }
    this.extraTargets.update((targets) => targets.filter((target) => target.skillId !== skill.id));
    this.stackTargets.update((targets) => [...targets, this.toTarget(skill)]);
    this.markEdited();
  }

  protected addExtra(skill: CatalogSkill): void {
    if (this.inExtra(skill.id) || this.inStack(skill.id)) {
      return;
    }
    this.extraTargets.update((targets) => [...targets, this.toTarget(skill)]);
    this.markEdited();
  }

  private addNamedTarget(list: 'stack' | 'extra', name: string): void {
    const label = name.trim();
    if (!label) {
      return;
    }
    const taken = [...this.stackTargets(), ...this.extraTargets()].some(
      (target) => target.customName?.toLowerCase() === label.toLowerCase(),
    );
    if (taken) {
      this.error.set('That skill is already on this goal.');
      return;
    }
    const existingHeld = this.held().find(
      (draft) => draft.customName?.toLowerCase() === label.toLowerCase(),
    );
    const target: TargetDraft = {
      skillId: null,
      customName: label,
      name: label,
      required: existingHeld ? nextProficiency(existingHeld.proficiency) : 'beginner',
    };
    if (list === 'stack') {
      this.stackTargets.update((targets) => [...targets, target]);
    } else {
      this.extraTargets.update((targets) => [...targets, target]);
    }
    this.goalQuery.set('');
    this.markEdited();
  }

  protected upskillDraft(draft: HeldDraft, targetLevel: Proficiency = 'expert'): void {
    const already =
      draft.skillId !== null
        ? this.inStack(draft.skillId)
        : this.namedTaken(draft.customName ?? draft.label);
    if (already) {
      return;
    }
    if (draft.skillId !== null) {
      this.extraTargets.update((targets) => targets.filter((item) => item.skillId !== draft.skillId));
    }
    this.stackTargets.update((targets) => [
      ...targets,
      {
        skillId: draft.skillId,
        customName: draft.customName,
        name: draft.label,
        required: targetLevel,
      },
    ]);
    this.markEdited();
  }

  protected draftAlreadyTarget(draft: HeldDraft): boolean {
    if (draft.skillId !== null) {
      return this.inStack(draft.skillId);
    }
    return this.namedTaken(draft.customName ?? draft.label);
  }

  protected upskillKey(suggestion: UpskillSuggestion): string {
    return suggestion.skill_id !== null
      ? `catalog:${suggestion.skill_id}`
      : `custom:${suggestion.name.toLowerCase()}`;
  }

  protected higherLevels(current: Proficiency): Proficiency[] {
    const index = PROFICIENCIES.indexOf(current);
    return PROFICIENCIES.slice(index + 1);
  }

  protected selectedUpskillTarget(suggestion: UpskillSuggestion): Proficiency {
    const chosen = this.upskillTargets()[this.upskillKey(suggestion)];
    return chosen ?? suggestion.target_proficiency;
  }

  protected setUpskillTarget(suggestion: UpskillSuggestion, value: Proficiency): void {
    const key = this.upskillKey(suggestion);
    this.upskillTargets.update((current) => ({ ...current, [key]: value }));
  }

  protected async createUpskillGoal(suggestion: UpskillSuggestion): Promise<void> {
    const profileId = this.session.profile()?.id;
    if (profileId === undefined || this.busy()) {
      return;
    }
    const targetLevel = this.selectedUpskillTarget(suggestion);
    this.busy.set(true);
    this.error.set(null);
    this.notice.set(null);
    try {
      const kind: GoalKind = suggestion.skill_id !== null ? 'stack' : 'project';
      const created = await firstValueFrom(
        this.goals.create(profileId, {
          title: `Upskill ${suggestion.name} to ${targetLevel}`.slice(0, 120),
          kind,
          description: `Level up ${suggestion.name} from ${suggestion.current_proficiency} to ${targetLevel}.`,
          skills: [
            {
              skill_id: suggestion.skill_id,
              custom_name: suggestion.custom_name,
              required_proficiency: targetLevel,
            },
          ],
          starting_skills: [
            {
              skill_id: suggestion.skill_id,
              custom_name: suggestion.custom_name,
              proficiency: suggestion.current_proficiency,
            },
          ],
        }),
      );
      const analysis = await firstValueFrom(this.goals.analyze(created.id));
      this.paths.update((paths) => [
        ...paths,
        {
          title: created.title,
          starts: this.startsFrom(created.starting_skills),
          analysis,
        },
      ]);
      await this.refreshUpskills(profileId);
      this.notice.set(
        `Added upskill goal for ${suggestion.name} (${suggestion.current_proficiency} to ${targetLevel}).`,
      );
    } catch (error) {
      this.error.set(this.readError(error));
    } finally {
      this.busy.set(false);
    }
  }

  protected namedTaken(name: string): boolean {
    const key = name.toLowerCase();
    return [...this.stackTargets(), ...this.extraTargets()].some(
      (target) => target.customName?.toLowerCase() === key,
    );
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
      const saved = await this.saveGoal(profileId);
      this.paths.update((paths) => [...paths, saved]);
      await this.refreshUpskills(profileId);
      this.drafting.set(false);
      this.edited.set(false);
      this.notice.set('Goal saved and learning path created.');
      setTimeout(() => document.getElementById('map')?.scrollIntoView({ block: 'start' }));
    } catch (error) {
      this.error.set(this.readError(error));
    } finally {
      this.busy.set(false);
    }
  }

  protected async removeStop(stop: MapStop): Promise<void> {
    this.busy.set(true);
    this.error.set(null);
    try {
      const updated =
        stop.skillId === null
          ? await firstValueFrom(this.goals.removeCustomSkill(stop.analysisId, stop.name))
          : await firstValueFrom(this.goals.removeSkill(stop.analysisId, stop.skillId));
      this.paths.update((paths) =>
        paths.map((path) =>
          path.analysis.id === stop.analysisId ? { ...path, analysis: updated } : path,
        ),
      );
    } catch (error) {
      this.error.set(this.readError(error));
    } finally {
      this.busy.set(false);
    }
  }

  protected stopsFor(path: SavedPath): MapStop[] {
    return [...path.analysis.missing, ...path.analysis.refresh].map((item) => ({
      key: item.skill_id === null ? `custom:${item.name}` : String(item.skill_id),
      name: item.name,
      level:
        item.transfer === 'refresh' && item.held_proficiency && item.required_proficiency
          ? `${item.held_proficiency} to ${item.required_proficiency}`
          : undefined,
      kind: this.transferLabel(item.transfer),
      reason: item.reason,
      skillId: item.skill_id,
      analysisId: path.analysis.id,
    }));
  }

  protected transferLabel(transfer: string): string {
    return (
      {
        prerequisite: 'Learn this first',
        direct_foundation: 'Next from what you know',
        partial: 'Close, but not the same',
        related: 'Nearby, still to learn',
        unrelated: 'A new direction',
        refresh: 'Strengthen what you have',
        skip: 'Already enough',
        added: 'Added to this path',
      }[transfer] ?? transfer.split('_').join(' ')
    );
  }

  private markEdited(): void {
    this.edited.set(true);
    this.error.set(null);
    this.notice.set(null);
  }

  private choices(term: string): SkillChoice[] {
    const query = term.trim();
    if (query.length === 0) {
      return [];
    }
    const found: SkillChoice[] = this.matchCatalog(query).map((skill) => ({
      skillId: skill.id,
      name: skill.name,
      create: false,
    }));
    const exact = this.session
      .catalog()
      .some((skill) => skill.name.toLowerCase() === query.toLowerCase());
    if (!exact && query.length <= 200) {
      found.push({ skillId: null, name: query, create: true });
    }
    return found;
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

  private toTarget(skill: CatalogSkill): TargetDraft {
    const existingHeld = this.held().find((draft) => draft.skillId === skill.id);
    const required: Proficiency = existingHeld
      ? nextProficiency(existingHeld.proficiency)
      : 'beginner';
    return { skillId: skill.id, customName: null, name: skill.name, required };
  }

  private goalSkillWrites(): GoalSkillWrite[] {
    return [...this.stackTargets(), ...this.extraTargets()].map((target) => ({
      skill_id: target.skillId,
      custom_name: target.customName,
      required_proficiency: target.required,
    }));
  }

  private startingWrites(): StartingSkillWrite[] {
    return this.held().map((draft) => ({
      skill_id: draft.skillId,
      custom_name: draft.customName,
      proficiency: draft.proficiency,
    }));
  }

  private startsFrom(skills: StartingSkill[]): MapSkill[] {
    return skills.map((skill) => ({ name: `${skill.name} (${skill.proficiency})` }));
  }

  private goalTitle(): string {
    const targets = this.stackTargets();
    if (targets.length === 1) {
      const only = targets[0];
      const alreadyHeld = this.held().some(
        (draft) =>
          (only.skillId !== null && draft.skillId === only.skillId) ||
          (only.customName !== null &&
            draft.customName?.toLowerCase() === only.customName.toLowerCase()),
      );
      if (alreadyHeld) {
        return `Upskill ${only.name} to ${only.required}`.slice(0, 120);
      }
      return `Learn ${only.name}`.slice(0, 120);
    }
    const names = targets.map((target) => target.name);
    if (names.length === 0) {
      return 'Learn a new skill';
    }
    return `Learn ${names[0]} and ${names.length - 1} more`.slice(0, 120);
  }

  private async saveGoal(profileId: number): Promise<SavedPath> {
    const skills = this.goalSkillWrites();
    const typedTitle = this.goalTitleInput().trim();
    const title = typedTitle || this.goalTitle();
    const kind: GoalKind =
      typedTitle.length > 0
        ? 'role'
        : skills.length === 1 && skills[0].skill_id !== null
          ? 'stack'
          : 'project';
    const created = await firstValueFrom(
      this.goals.create(profileId, {
        title: title.slice(0, 120),
        kind,
        description: '',
        skills,
        starting_skills: this.startingWrites(),
      }),
    );
    const analysis = await firstValueFrom(this.goals.analyze(created.id));
    await firstValueFrom(this.pathApi.create(created.id)).catch(() => null);
    this.goalTitleInput.set('');
    this.stackTargets.set([]);
    this.extraTargets.set([]);
    return {
      title: created.title,
      starts: this.startsFrom(created.starting_skills),
      analysis,
    };
  }

  private async refreshUpskills(profileId: number): Promise<void> {
    try {
      const check = await firstValueFrom(this.goals.upskillCheck(profileId));
      this.upskills.set(check.suggestions);
    } catch {
      this.upskills.set([]);
    }
  }

  private async load(): Promise<void> {
    const profileId = this.session.profile()?.id;
    if (profileId === undefined) {
      this.ready.set(true);
      this.drafting.set(true);
      return;
    }
    try {
      const [goals, check] = await Promise.all([
        firstValueFrom(this.goals.list(profileId)),
        firstValueFrom(this.goals.upskillCheck(profileId)).catch(() => null),
      ]);
      if (check) {
        this.upskills.set(check.suggestions);
      }
      const saved: SavedPath[] = [];
      for (const goal of goals) {
        try {
          saved.push({
            title: goal.title,
            starts: this.startsFrom(goal.starting_skills),
            analysis: await firstValueFrom(this.goals.latest(goal.id)),
          });
        } catch (error) {
          if (!(error instanceof HttpErrorResponse) || error.status !== 404) {
            throw error;
          }
        }
      }
      if (!this.edited()) {
        const profileSkills = this.profileHeldDrafts();
        this.held.set(profileSkills);
        this.paths.set(saved);
        this.drafting.set(false);
      }
    } catch (error) {
      this.error.set(this.readError(error));
      this.drafting.set(true);
    } finally {
      this.ready.set(true);
    }
  }

  private profileHeldDrafts(): HeldDraft[] {
    const profile = this.session.profile();
    if (!profile) {
      return [];
    }
    return profile.skills.map((skill) => ({
      rowId: skill.id,
      skillId: skill.skill_id,
      customName: skill.custom_name,
      label: skill.skill_name ?? skill.custom_name ?? '',
      proficiency: skill.proficiency,
      years: skill.years_experience,
    }));
  }

  private async syncProfileSkills(): Promise<boolean> {
    const profile = this.session.profile();
    if (!profile) {
      return true;
    }
    this.busy.set(true);
    this.error.set(null);
    try {
      const existing = profile.skills;
      const drafts = this.held();
      const keptIds = new Set(drafts.map((d) => d.rowId).filter((id): id is number => id !== null));

      for (const row of existing) {
        if (!keptIds.has(row.id)) {
          await firstValueFrom(this.profiles.removeSkill(profile.id, row.id));
        }
      }
      for (const draft of drafts) {
        if (draft.rowId === null) {
          await firstValueFrom(
            this.profiles.addSkill(profile.id, {
              skill_id: draft.skillId,
              custom_name: draft.customName,
              proficiency: draft.proficiency,
              years_experience: draft.years,
            }),
          );
        } else {
          const prev = existing.find((row) => row.id === draft.rowId);
          if (prev && prev.proficiency !== draft.proficiency) {
            await firstValueFrom(
              this.profiles.updateSkill(profile.id, draft.rowId, {
                proficiency: draft.proficiency,
                years_experience: draft.years,
              }),
            );
          }
        }
      }

      const refreshed = await firstValueFrom(this.profiles.getProfile(profile.id));
      this.session.setProfile(refreshed);
      this.held.set(this.profileHeldDrafts());
      await this.refreshUpskills(profile.id);
      return true;
    } catch (error) {
      this.error.set(this.readError(error));
      return false;
    } finally {
      this.busy.set(false);
    }
  }

  private readError(error: unknown): string {
    if (error instanceof HttpErrorResponse) {
      const detail = error.error?.detail;
      if (typeof detail === 'string') {
        return detail;
      }
      if (error.status === 0) {
        return 'We can’t reach the app right now. Check your connection, then try again.';
      }
    }
    return 'We couldn’t save this goal. Try again.';
  }
}
