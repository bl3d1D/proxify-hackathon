import { HttpErrorResponse } from '@angular/common/http';
import { Component, computed, inject, signal } from '@angular/core';
import { firstValueFrom } from 'rxjs';

import {
  CatalogSkill,
  DraftSkill,
  PROFICIENCIES,
  Proficiency,
  Profile,
  SkillPreset,
} from './profile.models';
import { ProfileService } from './profile.service';

const STORAGE_KEY = 'metamorphosis.profile';
const LEGACY_STORAGE_KEY = 'metamorphosis.profileId';

interface StoredProfile {
  id: number;
  accessToken: string;
}

@Component({
  selector: 'app-profile-page',
  templateUrl: './profile-page.html',
})
export class ProfilePage {
  private readonly api = inject(ProfileService);

  protected readonly proficiencies = PROFICIENCIES;
  protected readonly loading = signal(true);
  protected readonly saving = signal(false);
  protected readonly browsing = signal(false);
  protected readonly error = signal<string | null>(null);
  protected readonly notice = signal<string | null>(null);
  protected readonly catalog = signal<CatalogSkill[]>([]);
  protected readonly presets = signal<SkillPreset[]>([]);
  protected readonly profileId = signal<number | null>(null);
  protected readonly displayName = signal('');
  protected readonly hoursPerWeek = signal(5);
  protected readonly query = signal('');
  protected readonly customName = signal('');
  protected readonly drafts = signal<DraftSkill[]>([]);

  private savedRowIds: number[] = [];

  protected readonly canSave = computed(() => {
    const name = this.displayName().trim();
    const hours = this.hoursPerWeek();
    return (
      !this.loading() &&
      !this.saving() &&
      name.length > 0 &&
      name.length <= 120 &&
      hours >= 0.5 &&
      hours <= 40
    );
  });

  protected readonly searchResults = computed(() => {
    const term = this.query().trim().toLowerCase();
    const skills = this.catalog();
    const source = this.browsing() || term.length > 0 ? skills : [];
    const matched = term
      ? source.filter((skill) => skill.name.toLowerCase().includes(term))
      : source;
    return matched.slice(0, this.browsing() && term.length === 0 ? 100 : 12);
  });

  constructor() {
    void this.load();
  }

  protected parentName(skill: CatalogSkill): string | null {
    if (skill.parent_id === null) {
      return null;
    }
    return this.catalog().find((item) => item.id === skill.parent_id)?.name ?? null;
  }

  protected alreadyAdded(skillId: number): boolean {
    return this.drafts().some((draft) => draft.skillId === skillId);
  }

  protected onName(event: Event): void {
    this.displayName.set(this.inputValue(event));
    this.notice.set(null);
  }

  protected onHours(event: Event): void {
    const value = Number(this.inputValue(event));
    this.hoursPerWeek.set(Number.isFinite(value) ? value : 0);
    this.notice.set(null);
  }

  protected onQuery(event: Event): void {
    this.query.set(this.inputValue(event));
  }

  protected onCustomName(event: Event): void {
    this.customName.set(this.inputValue(event));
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

  protected setYears(index: number, event: Event): void {
    const years = Number(this.inputValue(event));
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

  protected startNew(): void {
    const hadProfile = this.profileId() !== null;
    localStorage.removeItem(STORAGE_KEY);
    localStorage.removeItem(LEGACY_STORAGE_KEY);
    this.api.useToken(null);
    this.profileId.set(null);
    this.displayName.set('');
    this.hoursPerWeek.set(5);
    this.drafts.set([]);
    this.savedRowIds = [];
    this.notice.set(
      hadProfile
        ? 'This browser no longer has a key. The previous profile cannot be opened here.'
        : null,
    );
    this.error.set(null);
  }

  protected async save(): Promise<void> {
    if (!this.canSave()) {
      return;
    }
    this.saving.set(true);
    this.error.set(null);
    this.notice.set(null);
    const weeklyMinutes = Math.round(this.hoursPerWeek() * 60);
    const body = { display_name: this.displayName().trim(), weekly_minutes: weeklyMinutes };
    try {
      let profileId = this.profileId();
      if (profileId === null) {
        const created = await firstValueFrom(this.api.createProfile(body));
        profileId = created.id;
        this.remember(created.id, created.access_token);
      } else {
        await firstValueFrom(this.api.updateProfile(profileId, body));
      }
      await this.syncSkills(profileId);
      const fresh = await firstValueFrom(this.api.getProfile(profileId));
      this.applyProfile(fresh);
      this.notice.set('Profile saved. Only this browser can open it.');
    } catch (error) {
      this.error.set(this.readError(error));
    } finally {
      this.saving.set(false);
    }
  }

  private async load(): Promise<void> {
    this.loading.set(true);
    this.error.set(null);
    try {
      const [skills, presets] = await Promise.all([
        firstValueFrom(this.api.skills()),
        firstValueFrom(this.api.presets()),
      ]);
      this.catalog.set(skills);
      this.presets.set(presets);
      localStorage.removeItem(LEGACY_STORAGE_KEY);
      const stored = this.readStored();
      if (stored) {
        this.api.useToken(stored.accessToken);
        await this.openStored(stored.id);
      }
    } catch {
      this.error.set('The API is not reachable. Start the Python server, then refresh this page.');
    } finally {
      this.loading.set(false);
    }
  }

  private async openStored(id: number): Promise<void> {
    try {
      const profile = await firstValueFrom(this.api.getProfile(id));
      this.applyProfile(profile);
    } catch {
      localStorage.removeItem(STORAGE_KEY);
      this.error.set('This browser could not open its saved profile. Start a new one.');
    }
  }

  private applyProfile(profile: Profile): void {
    this.profileId.set(profile.id);
    this.displayName.set(profile.display_name);
    this.hoursPerWeek.set(profile.weekly_minutes / 60);
    this.savedRowIds = profile.skills.map((skill) => skill.id);
    this.drafts.set(
      profile.skills.map((skill) => ({
        rowId: skill.id,
        skillId: skill.skill_id,
        customName: skill.custom_name,
        label: skill.skill_name ?? skill.custom_name ?? 'Skill',
        parentLabel: skill.skill_id === null ? 'Not in the catalog' : this.parentLabel(skill.skill_id),
        proficiency: skill.proficiency,
        years: skill.years_experience,
      })),
    );
  }

  private parentLabel(skillId: number): string | null {
    const skill = this.catalog().find((item) => item.id === skillId);
    if (!skill) {
      return null;
    }
    return this.parentName(skill);
  }

  private async syncSkills(profileId: number): Promise<void> {
    const drafts = this.drafts();
    const kept = new Set(drafts.flatMap((draft) => (draft.rowId === null ? [] : [draft.rowId])));
    for (const rowId of this.savedRowIds) {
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

  private remember(id: number, accessToken: string): void {
    this.api.useToken(accessToken);
    this.profileId.set(id);
    localStorage.setItem(STORAGE_KEY, JSON.stringify({ id, accessToken }));
  }

  private readStored(): StoredProfile | null {
    const raw = localStorage.getItem(STORAGE_KEY);
    if (!raw) {
      return null;
    }
    try {
      const parsed = JSON.parse(raw) as Partial<StoredProfile>;
      if (typeof parsed.id !== 'number' || typeof parsed.accessToken !== 'string' || !parsed.accessToken) {
        localStorage.removeItem(STORAGE_KEY);
        return null;
      }
      return { id: parsed.id, accessToken: parsed.accessToken };
    } catch {
      localStorage.removeItem(STORAGE_KEY);
      return null;
    }
  }

  private inputValue(event: Event): string {
    return (event.target as HTMLInputElement).value;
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
      return 'Check the name, the weekly hours, and the skills, then save again.';
    }
    return 'The profile could not be saved.';
  }
}
