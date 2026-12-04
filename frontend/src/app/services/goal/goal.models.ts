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
}

export interface GoalSkillWrite {
  skill_id: number | null;
  custom_name: string | null;
  required_proficiency: Proficiency;
}

export interface GoalWrite {
  title: string;
  kind: GoalKind;
  description: string;
  skills: GoalSkillWrite[];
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
