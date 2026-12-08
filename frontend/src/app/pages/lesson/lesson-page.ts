import { HttpErrorResponse } from '@angular/common/http';
import { Component, computed, inject, signal } from '@angular/core';
import { ActivatedRoute, RouterLink } from '@angular/router';
import { firstValueFrom } from 'rxjs';

import { Button } from '../../components/button/button';
import { Icon } from '../../components/icon/icon';
import { Spinner } from '../../components/spinner/spinner';
import { Notice } from '../../components/notice/notice';
import { CoachResponse, Lesson, Lessons } from '../../services/path/path.models';
import { PathService } from '../../services/path/path.service';

@Component({
  selector: 'app-lesson-page',
  imports: [Button, Icon, Notice, RouterLink, Spinner],
  templateUrl: './lesson-page.html',
  styleUrl: './lesson-page.css',
})
export class LessonPage {
  private readonly paths = inject(PathService);
  private readonly route = inject(ActivatedRoute);

  protected readonly ready = signal(false);
  protected readonly course = signal<Lessons | null>(null);
  protected readonly current = signal(1);
  protected readonly picks = signal<number[]>([]);
  protected readonly wrong = signal<number[]>([]);
  protected readonly notice = signal<string | null>(null);
  protected readonly error = signal<string | null>(null);
  protected readonly busy = signal(false);
  protected readonly question = signal('');
  protected readonly coachBusy = signal(false);
  protected readonly coachReply = signal<CoachResponse | null>(null);
  protected readonly coachError = signal<string | null>(null);

  protected readonly lesson = computed(() => {
    const course = this.course();
    return course?.lessons.find((item) => item.number === this.current()) ?? null;
  });

  protected readonly canAsk = computed(
    () => !this.coachBusy() && this.question().trim().length >= 2 && this.course() !== null,
  );

  protected readonly canCheck = computed(() => {
    const lesson = this.lesson();
    if (!lesson || lesson.learned || this.busy()) {
      return false;
    }
    return this.picks().length === lesson.questions.length && this.picks().every((pick) => pick >= 0);
  });

  constructor() {
    this.route.paramMap.subscribe((params) => {
      const stepId = Number(params.get('stepId'));
      if (Number.isInteger(stepId)) {
        void this.load(stepId);
      }
    });
  }

  protected choose(question: number, choice: number): void {
    this.picks.update((picks) => picks.map((pick, index) => (index === question ? choice : pick)));
    this.wrong.set([]);
    this.notice.set(null);
  }

  protected open(lesson: Lesson): void {
    if (!lesson.open) {
      return;
    }
    this.current.set(lesson.number);
    this.picks.set(lesson.questions.map(() => -1));
    this.wrong.set([]);
    this.notice.set(null);
  }

  protected async check(): Promise<void> {
    const course = this.course();
    const lesson = this.lesson();
    if (!course || !lesson || !this.canCheck()) {
      return;
    }
    this.busy.set(true);
    this.error.set(null);
    this.notice.set(null);
    try {
      const result = await firstValueFrom(
        this.paths.answer(course.step_id, lesson.number, this.picks()),
      );
      if (!result.learned) {
        this.wrong.set(result.wrong);
        this.notice.set('Those answers don’t match the lesson. Read it again, then try once more.');
        return;
      }
      this.course.update((current) => {
        if (!current) {
          return current;
        }
        return {
          ...current,
          lessons_learned: result.lessons_learned,
          goal_percent: result.goal_percent,
          lessons: current.lessons.map((item) => {
            if (item.number === lesson.number) {
              return { ...item, learned: true, open: true };
            }
            if (item.number === lesson.number + 1) {
              return { ...item, open: true };
            }
            return item;
          }),
        };
      });
      if (result.step_completed) {
        this.notice.set(
          `${lesson.title} is learned. This skill is done. ${result.goal_percent}% completed toward this goal.`,
        );
        return;
      }
      this.notice.set(`Lesson learned. ${result.goal_percent}% completed toward this goal.`);
      const next = this.course()?.lessons.find((item) => item.number === lesson.number + 1);
      if (next) {
        this.open(next);
        this.notice.set(`Lesson learned. ${result.goal_percent}% completed toward this goal.`);
      }
    } catch (error) {
      this.error.set(this.detail(error, 'We couldn’t save those answers. Try again.'));
    } finally {
      this.busy.set(false);
    }
  }

  protected setQuestion(value: string): void {
    this.question.set(value);
    this.coachError.set(null);
  }

  protected async askCoach(simulateFailure = false): Promise<void> {
    const course = this.course();
    const prompt = this.question().trim();
    if (!course || prompt.length < 2 || this.coachBusy()) {
      return;
    }
    this.coachBusy.set(true);
    this.coachError.set(null);
    try {
      const reply = await firstValueFrom(
        this.paths.coach(course.step_id, {
          question: prompt,
          lesson_number: this.current(),
          simulate_failure: simulateFailure,
        }),
      );
      this.coachReply.set(reply);
    } catch (error) {
      this.coachError.set(this.detail(error, 'We couldn’t reach the coach right now. Try again.'));
    } finally {
      this.coachBusy.set(false);
    }
  }

  private async load(stepId: number): Promise<void> {
    this.ready.set(false);
    this.error.set(null);
    this.notice.set(null);
    try {
      const course = await firstValueFrom(this.paths.lessons(stepId));
      this.course.set(course);
      const next = course.lessons.find((lesson) => lesson.open && !lesson.learned) ?? course.lessons[0];
      this.current.set(next.number);
      this.picks.set(next.questions.map(() => -1));
      this.wrong.set([]);
    } catch (error) {
      this.course.set(null);
      this.error.set(this.detail(error, 'We couldn’t open these lessons. Go back and try again.'));
    } finally {
      this.ready.set(true);
    }
  }

  private detail(error: unknown, fallback: string): string {
    if (error instanceof HttpErrorResponse && typeof error.error?.detail === 'string') {
      return error.error.detail;
    }
    return fallback;
  }
}
