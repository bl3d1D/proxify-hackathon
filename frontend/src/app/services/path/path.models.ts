export interface LearningStep {
  id: number;
  path_id: number;
  skill_id: number | null;
  custom_name: string | null;
  title: string;
  description: string;
  objectives: string[];
  exercise: string;
  estimated_minutes: number;
  position: number;
  transfer: string;
  reason: string;
  status: 'not_started' | 'in_progress' | 'completed';
  scheduled_start: string;
  completed_at: string | null;
  prerequisite_step_ids: number[];
}

export interface LearningPath {
  id: number;
  goal_id: number;
  analysis_id: number;
  version: number;
  total_estimated_minutes: number;
  weekly_minutes: number;
  anchor_date: string;
  ai_status: string;
  fallback_reason: string;
  critic_document: string;
  steps: LearningStep[];
}

export interface CoachRequest {
  question: string;
  lesson_number?: number | null;
  simulate_failure?: boolean;
}

export interface CoachResponse {
  answer: string;
  source: 'ai' | 'fallback';
  model: string;
  fallback_reason: string;
}

export interface AgentStatus {
  enabled: boolean;
  provider_mode: string;
  model: string;
}

export interface CareerChatMessage {
  role: 'user' | 'assistant';
  content: string;
  source?: 'ai' | 'fallback';
  model?: string;
  fallbackReason?: string;
}

export interface CareerChatRequest {
  messages: Array<{ role: 'user' | 'assistant'; content: string }>;
  current_route?: string;
  simulate_failure?: boolean;
}

export interface CareerChatResponse {
  reply: string;
  source: 'ai' | 'fallback';
  model: string;
  fallback_reason: string;
}

export interface ProgressEvent {
  id: number;
  step_id: number;
  from_status: string;
  to_status: string;
  note: string;
  created_at: string;
}

export interface PathProgress {
  path_id: number;
  completed: number;
  total: number;
  lessons_learned: number;
  lessons_total: number;
  percent: number;
  next_step: LearningStep | null;
  events: ProgressEvent[];
}

export interface LessonQuestion {
  prompt: string;
  choices: string[];
}

export interface Lesson {
  number: number;
  title: string;
  paragraphs: string[];
  questions: LessonQuestion[];
  learned: boolean;
  open: boolean;
}

export interface Lessons {
  step_id: number;
  skill: string;
  lessons_learned: number;
  lessons_total: number;
  goal_percent: number;
  lessons: Lesson[];
}

export interface LessonResult {
  learned: boolean;
  wrong: number[];
  lessons_learned: number;
  lessons_total: number;
  goal_percent: number;
  step_completed: boolean;
}

export interface RescheduleBody {
  weekly_minutes: number;
  as_of: string;
  missed_days: number;
}

export function dayLabel(iso: string): string {
  const [year, month, day] = iso.split('-').map(Number);
  return new Date(Date.UTC(year, month - 1, day)).toLocaleDateString('en-US', {
    month: 'short',
    day: 'numeric',
    timeZone: 'UTC',
  });
}

export function hoursLabel(minutes: number): string {
  const hours = minutes / 60;
  const text = Number.isInteger(hours) ? String(hours) : hours.toFixed(1);
  return hours === 1 ? '1 hour' : `${text} hours`;
}

export function statusLabel(status: string): string {
  if (status === 'in_progress') {
    return 'In progress';
  }
  if (status === 'completed') {
    return 'Done';
  }
  return 'Not started';
}

export function todayLocal(): string {
  const now = new Date();
  const year = now.getFullYear();
  const month = String(now.getMonth() + 1).padStart(2, '0');
  const day = String(now.getDate()).padStart(2, '0');
  return `${year}-${month}-${day}`;
}

export function whenLabel(iso: string): string {
  return new Date(iso).toLocaleString('en-US', {
    month: 'short',
    day: 'numeric',
    hour: 'numeric',
    minute: '2-digit',
  });
}
