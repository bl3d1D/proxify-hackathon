import { Proficiency } from '../profile/profile.models';

export type GoalKind = 'role' | 'project' | 'stack';

export interface GoalSkill {
  skill_id: number | null;
  name: string;
  custom_name: string | null;
  required_proficiency: Proficiency;
}

export interface Goal {
  id: number;
  profile_id: number;
  title: string;
  kind: GoalKind;
  description: string;
  skills: GoalSkill[];
  starting_skills: StartingSkill[];
}

export interface GoalSkillWrite {
  skill_id: number | null;
  custom_name: string | null;
  required_proficiency: Proficiency;
}

export interface StartingSkill {
  skill_id: number | null;
  name: string;
  custom_name: string | null;
  proficiency: Proficiency;
}

export interface StartingSkillWrite {
  skill_id: number | null;
  custom_name: string | null;
  proficiency: Proficiency;
}

export interface GoalWrite {
  title: string;
  kind: GoalKind;
  description: string;
  skills: GoalSkillWrite[];
  starting_skills: StartingSkillWrite[];
}

export interface GapItem {
  skill_id: number | null;
  custom_name: string | null;
  name: string;
  transfer: string;
  reason: string;
  hops: number | null;
  required_proficiency: string | null;
  held_proficiency: string | null;
  origin: string;
}

export interface GapAnalysis {
  id: number;
  goal_id: number;
  source: string;
  fresh: boolean;
  missing: GapItem[];
  transferable: GapItem[];
  refresh: GapItem[];
  skip: GapItem[];
  unrelated: GapItem[];
}

export interface UpskillSuggestion {
  skill_id: number | null;
  custom_name: string | null;
  name: string;
  current_proficiency: Proficiency;
  next_proficiency: Proficiency;
  target_proficiency: Proficiency;
  levels_to_expert: number;
  has_active_goal: boolean;
  reason: string;
}

export interface UpskillCheck {
  profile_id: number;
  checked_skills: number;
  suggestions: UpskillSuggestion[];
}
