import { HttpErrorResponse } from '@angular/common/http';
import { Component, computed, inject, linkedSignal, signal } from '@angular/core';
import { firstValueFrom } from 'rxjs';

import { Button } from '../../components/button/button';
import { Card } from '../../components/card/card';
import { Field } from '../../components/field/field';
import { Notice } from '../../components/notice/notice';
import {
  CatalogSkill,
  PROFICIENCIES,
  Proficiency,
  Profile,
  SkillPreset,
} from '../../services/profile/profile.models';
import { ProfileService } from '../../services/profile/profile.service';
import { SessionService } from '../../services/session/session.service';

interface DraftSkill {
  rowId: number | null;
  skillId: number | null;
  customName: string | null;
  label: string;
  parentLabel: string | null;
  proficiency: Proficiency;
  years: number;
}

@Component({
  selector: 'app-profile-page',
  imports: [Button, Card, Field, Notice],
  templateUrl: './profile-page.html',
  styleUrl: './profile-page.css',
})
export class ProfilePage {
  private readonly api = inject(ProfileService);
  private readonly session = inject(SessionService);

  protected readonly catalog = this.session.catalog;
  protected readonly presets = this.session.presets;
  protected readonly proficiencies = PROFICIENCIES;
  protected readonly saving = signal(false);
  protected readonly browsing = signal(false);
  protected readonly error = signal<string | null>(null);
  protected readonly notice = linkedSignal(() => this.session.notice());
  protected readonly query = signal('');
  protected readonly customName = signal('');
  protected readonly displayName = linkedSignal(
    () => this.session.profile()?.display_name ?? '',
  );
  protected readonly hoursPerWeek = linkedSignal(
    () => (this.session.profile()?.weekly_minutes ?? 300) / 60,
  );
  protected readonly drafts = linkedSignal(() =>
    (this.session.profile()?.skills ?? []).map((skill) => this.toDraft(skill.skill_id, skill)),
  );

  protected readonly canSave = computed(() => {
    const name = this.displayName().trim();
    const hours = this.hoursPerWeek();
    return !this.saving() && name.length > 0 && name.length <= 120 && hours >= 0.5 && hours <= 40;
  });

  protected readonly searchResults = computed(() => {
    const term = this.query().trim().toLowerCase();
    const source = this.browsing() || term.length > 0 ? this.catalog() : [];
    const matched = term
      ? source.filter((skill) => skill.name.toLowerCase().includes(term))
      : source;
    return matched.slice(0, this.browsing() && term.length === 0 ? 100 : 12);
  });

  protected parentName(skill: CatalogSkill): string | null {
    if (skill.parent_id === null) {
      return null;
    }
    return this.catalog().find((item) => item.id === skill.parent_id)?.name ?? null;
  }

  protected alreadyAdded(skillId: number): boolean {
    return this.drafts().some((draft) => draft.skillId === skillId);
  }

  protected onName(value: string): void {
    this.displayName.set(value);
    this.notice.set(null);
  }

  protected onHours(value: string): void {
    const hours = Number(value);
    this.hoursPerWeek.set(Number.isFinite(hours) ? hours : 0);
    this.notice.set(null);
  }

  protected addCatalogSkill(skill: CatalogSkill): void {
    if (this.alreadyAdded(skill.id)) {
      return;
    }
    this.drafts.update((drafts) => [
      ...drafts,
      {
        rowId: null,
        skillId: skill.id,
        customName: null,
        label: skill.name,
        parentLabel: this.parentName(skill),
        proficiency: 'intermediate',
        years: 1,
      },
    ]);
    this.notice.set(null);
  }

  protected addPreset(preset: SkillPreset): void {
    for (const skillId of preset.skill_ids) {
      const skill = this.catalog().find((item) => item.id === skillId);
      if (skill) {
        this.addCatalogSkill(skill);
      }
    }
  }

  protected addCustomSkill(): void {
    const name = this.customName().trim();
    if (!name) {
      return;
    }
    const exists = this.drafts().some(
      (draft) => draft.customName?.toLowerCase() === name.toLowerCase(),
    );
    if (exists) {
      this.error.set('That custom skill is already on the profile.');
      return;
    }
    this.drafts.update((drafts) => [
      ...drafts,
      {
        rowId: null,
        skillId: null,
        customName: name,
        label: name,
        parentLabel: 'Not in the catalog',
        proficiency: 'intermediate',
        years: 0,
      },
    ]);
    this.customName.set('');
    this.error.set(null);
  }

  protected setProficiency(index: number, proficiency: Proficiency): void {
    this.drafts.update((drafts) =>
      drafts.map((draft, draftIndex) => (draftIndex === index ? { ...draft, proficiency } : draft)),
    );
    this.notice.set(null);
  }

  protected setYears(index: number, value: string): void {
    const years = Number(value);
    this.drafts.update((drafts) =>
      drafts.map((draft, draftIndex) =>
        draftIndex === index ? { ...draft, years: Number.isFinite(years) ? years : 0 } : draft,
      ),
    );
    this.notice.set(null);
  }

  protected removeDraft(index: number): void {
    this.drafts.update((drafts) => drafts.filter((_, draftIndex) => draftIndex !== index));
    this.notice.set(null);
  }

  protected async save(): Promise<void> {
    const profileId = this.session.profile()?.id;
    if (!this.canSave() || profileId === undefined) {
      return;
    }
    this.saving.set(true);
    this.error.set(null);
    this.notice.set(null);
    const weeklyMinutes = Math.round(this.hoursPerWeek() * 60);
    try {
      await firstValueFrom(
        this.api.updateProfile(profileId, {
          display_name: this.displayName().trim(),
          weekly_minutes: weeklyMinutes,
        }),
      );
      await this.syncSkills(profileId);
      const fresh = await firstValueFrom(this.api.getProfile(profileId));
      this.session.setProfile(fresh);
      this.notice.set('Profile saved to your account.');
    } catch (error) {
      this.error.set(this.readError(error));
    } finally {
      this.saving.set(false);
    }
  }

  private toDraft(skillId: number | null, skill: Profile['skills'][number]): DraftSkill {
    return {
      rowId: skill.id,
      skillId,
      customName: skill.custom_name,
      label: skill.skill_name ?? skill.custom_name ?? 'Skill',
      parentLabel: skillId === null ? 'Not in the catalog' : this.parentLabel(skillId),
      proficiency: skill.proficiency,
      years: skill.years_experience,
    };
  }

  private parentLabel(skillId: number): string | null {
    const skill = this.catalog().find((item) => item.id === skillId);
    return skill ? this.parentName(skill) : null;
  }

  private async syncSkills(profileId: number): Promise<void> {
    const drafts = this.drafts();
    const kept = new Set(drafts.flatMap((draft) => (draft.rowId === null ? [] : [draft.rowId])));
    for (const rowId of this.session.profile()?.skills.map((skill) => skill.id) ?? []) {
      if (!kept.has(rowId)) {
        await firstValueFrom(this.api.deleteSkill(profileId, rowId));
      }
    }
    for (const draft of drafts) {
      if (draft.rowId === null) {
        await firstValueFrom(
          this.api.addSkill(profileId, {
            skill_id: draft.skillId,
            custom_name: draft.customName,
            proficiency: draft.proficiency,
            years_experience: draft.years,
          }),
        );
      } else {
        await firstValueFrom(
          this.api.updateSkill(profileId, draft.rowId, {
            proficiency: draft.proficiency,
            years_experience: draft.years,
          }),
        );
      }
    }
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
    return 'Check the name, the weekly hours, and the skills, then save again.';
  }
}
