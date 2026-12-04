export type Proficiency = 'beginner' | 'intermediate' | 'advanced' | 'expert';

export const PROFICIENCIES: Proficiency[] = ['beginner', 'intermediate', 'advanced', 'expert'];

export interface CatalogSkill {
  id: number;
  name: string;
  parent_id: number | null;
}

export interface SkillPreset {
  id: string;
  name: string;
  description: string;
  skill_ids: number[];
}

export interface ProfileSkill {
  id: number;
  skill_id: number | null;
  skill_name: string | null;
  custom_name: string | null;
  proficiency: Proficiency;
  years_experience: number;
}

export interface Profile {
  id: number;
  display_name: string;
  weekly_minutes: number;
  skills: ProfileSkill[];
}

export interface ProfileSummary {
  id: number;
  display_name: string;
  weekly_minutes: number;
  skill_count: number;
}

export interface DraftSkill {
  rowId: number | null;
  skillId: number | null;
  customName: string | null;
  label: string;
  parentLabel: string | null;
  proficiency: Proficiency;
  years: number;
}
