import { HttpErrorResponse } from '@angular/common/http';
import { Component, computed, inject, signal } from '@angular/core';
import { firstValueFrom } from 'rxjs';

import { AuthService } from '../auth/auth.service';
import {
  CatalogSkill,
  DraftSkill,
  PROFICIENCIES,
  Proficiency,
  Profile,
  SkillPreset,
} from './profile.models';
import { ProfileService } from './profile.service';

@Component({
  selector: 'app-profile-page',
  templateUrl: './profile-page.html',
})
export class ProfilePage {
  private readonly api = inject(ProfileService);
  private readonly auth = inject(AuthService);

  protected readonly proficiencies = PROFICIENCIES;
  protected readonly loading = signal(true);
  protected readonly saving = signal(false);
  protected readonly signingIn = signal(false);
  protected readonly mode = signal<'register' | 'login'>('register');
  protected readonly email = signal('');
  protected readonly password = signal('');
  protected readonly accountEmail = signal<string | null>(null);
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

  protected readonly canSubmitAuth = computed(() => {
    const email = this.email().trim();
    const password = this.password();
    if (this.signingIn() || !email.includes('@') || !email.includes('.')) {
      return false;
    }
    if (this.mode() === 'register') {
      return password.length >= 8 && this.displayName().trim().length > 0;
    }
    return password.length > 0;
  });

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

  protected onEmail(event: Event): void {
    this.email.set(this.inputValue(event));
    this.error.set(null);
  }

  protected onPassword(event: Event): void {
    this.password.set(this.inputValue(event));
    this.error.set(null);
  }

  protected toggleMode(): void {
    this.mode.set(this.mode() === 'register' ? 'login' : 'register');
    this.password.set('');
    this.error.set(null);
    this.notice.set(null);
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

  protected logout(): void {
    this.auth.clear();
    this.accountEmail.set(null);
    this.profileId.set(null);
    this.password.set('');
    this.displayName.set('');
    this.hoursPerWeek.set(5);
    this.drafts.set([]);
    this.savedRowIds = [];
    this.mode.set('login');
    this.notice.set(null);
    this.error.set(null);
  }

  protected async submitAuth(): Promise<void> {
    if (!this.canSubmitAuth()) {
      return;
    }
    this.signingIn.set(true);
    this.error.set(null);
    this.notice.set(null);
    const email = this.email().trim();
    const password = this.password();
    try {
      const result =
        this.mode() === 'register'
          ? await firstValueFrom(
              this.auth.register({
                email,
                password,
                display_name: this.displayName().trim(),
              }),
            )
          : await firstValueFrom(this.auth.login({ email, password }));
      this.auth.remember(result.access_token);
      this.accountEmail.set(result.user.email);
      this.password.set('');
      this.applyProfile(result.profile);
      this.notice.set(
        this.mode() === 'register'
          ? 'Account created. This profile is saved to it.'
          : 'Signed in. This is the profile saved for your account.',
      );
    } catch (error) {
      this.error.set(this.readError(error));
    } finally {
      this.signingIn.set(false);
    }
  }

  protected async save(): Promise<void> {
    const profileId = this.profileId();
    if (!this.canSave() || profileId === null) {
      return;
    }
    this.saving.set(true);
    this.error.set(null);
    this.notice.set(null);
    const weeklyMinutes = Math.round(this.hoursPerWeek() * 60);
    const body = { display_name: this.displayName().trim(), weekly_minutes: weeklyMinutes };
    try {
      await firstValueFrom(this.api.updateProfile(profileId, body));
      await this.syncSkills(profileId);
      const fresh = await firstValueFrom(this.api.getProfile(profileId));
      this.applyProfile(fresh);
      this.notice.set('Profile saved to your account.');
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
      if (this.auth.token()) {
        await this.restoreSession();
      }
    } catch {
      this.error.set('The API is not reachable. Start the Python server, then refresh this page.');
    } finally {
      this.loading.set(false);
    }
  }

  private async restoreSession(): Promise<void> {
    try {
      const session = await firstValueFrom(this.auth.me());
      this.accountEmail.set(session.user.email);
      this.email.set(session.user.email);
      this.applyProfile(session.profile);
    } catch (error) {
      this.auth.clear();
      this.accountEmail.set(null);
      if (error instanceof HttpErrorResponse && error.status === 401) {
        this.error.set('Sign in again to open your profile.');
        return;
      }
      throw error;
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
      if (error.status === 422 && !this.accountEmail()) {
        return 'Use a real email, a password of at least 8 characters, and a name.';
      }
      return 'Check the name, the weekly hours, and the skills, then save again.';
    }
    return 'The profile could not be saved.';
  }
}
