export type Proficiency = 'beginner' | 'intermediate' | 'advanced' | 'expert';

export const PROFICIENCIES: Proficiency[] = ['beginner', 'intermediate', 'advanced', 'expert'];

export function proficiencyLabel(level: string): string {
  switch (level) {
    case 'beginner':
      return 'Beginner (junior)';
    case 'intermediate':
      return 'Intermediate (mid)';
    case 'advanced':
      return 'Advanced (senior)';
    case 'expert':
      return 'Expert';
    default:
      return level;
  }
}

export function nextProficiency(level: Proficiency): Proficiency {
  if (level === 'beginner') {
    return 'intermediate';
  }
  if (level === 'intermediate') {
    return 'advanced';
  }
  return 'expert';
}

export interface CatalogSkill {
  id: number;
  name: string;
  parent_id: number | null;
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

export interface RadarAxis {
  domain: string;
  score: number;
  matched_skills: string[];
}

export interface ProfileStrength {
  profile_id: number;
  axes: RadarAxis[];
}

