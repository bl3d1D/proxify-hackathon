import { HttpErrorResponse } from '@angular/common/http';
import { Component, computed, inject, signal } from '@angular/core';
import { ActivatedRoute, RouterLink } from '@angular/router';
import { firstValueFrom } from 'rxjs';

import { Button } from '../../components/button/button';
import { Icon } from '../../components/icon/icon';
import { Spinner } from '../../components/spinner/spinner';
import { Notice } from '../../components/notice/notice';
import { StudyNote } from '../../services/note/note.models';
import { NoteService } from '../../services/note/note.service';
import { Lesson, Lessons } from '../../services/path/path.models';
import { PathService } from '../../services/path/path.service';
import { ProfileService } from '../../services/profile/profile.service';
import { SessionService } from '../../services/session/session.service';

@Component({
  selector: 'app-lesson-page',
  imports: [Button, Icon, Notice, RouterLink, Spinner],
  templateUrl: './lesson-page.html',
  styleUrl: './lesson-page.css',
})
export class LessonPage {
  private readonly paths = inject(PathService);
  private readonly notesApi = inject(NoteService);
  private readonly profiles = inject(ProfileService);
  private readonly session = inject(SessionService);
  private readonly route = inject(ActivatedRoute);

  protected readonly ready = signal(false);
  protected readonly course = signal<Lessons | null>(null);
  protected readonly current = signal(1);
  protected readonly picks = signal<number[]>([]);
  protected readonly wrong = signal<number[]>([]);
  protected readonly notice = signal<string | null>(null);
  protected readonly error = signal<string | null>(null);
  protected readonly busy = signal(false);
  protected readonly lessonNotes = signal<StudyNote[]>([]);
  protected readonly noteDraft = signal('');
  protected readonly noteLink = signal('');
  protected readonly noteBusy = signal(false);
  protected readonly noteError = signal<string | null>(null);
  protected readonly noteSaved = signal<string | null>(null);

  protected readonly lesson = computed(() => {
    const course = this.course();
    return course?.lessons.find((item) => item.number === this.current()) ?? null;
  });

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
        const profile = this.session.profile();
        if (profile) {
          void firstValueFrom(this.profiles.getProfile(profile.id))
            .then((updated) => this.session.setProfile(updated))
            .catch(() => null);
        }
        this.notice.set(
          `Course finished! ${course.skill} has been added to your profile. ${result.goal_percent}% completed toward this goal.`,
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

  protected async saveLessonNote(): Promise<void> {
    const course = this.course();
    const lesson = this.lesson();
    const text = this.noteDraft().trim();
    if (!course || !lesson || !text || this.noteBusy()) {
      return;
    }
    const rawLink = this.noteLink().trim();
    const links: Array<{ title: string; url: string }> = [];
    if (rawLink) {
      if (/\s/.test(rawLink)) {
        this.noteError.set('Links cannot contain spaces.');
        return;
      }
      const normalized = /^https?:\/\//i.test(rawLink) ? rawLink : `https://${rawLink}`;
      try {
        const parsed = new URL(normalized);
        const validHost =
          /^(localhost|(\d{1,3}\.){3}\d{1,3}|([a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?\.)+[a-z]{2,63})$/i.test(
            parsed.hostname,
          );
        if ((parsed.protocol !== 'http:' && parsed.protocol !== 'https:') || !validHost) {
          throw new Error('bad url');
        }
        links.push({ title: parsed.hostname, url: parsed.toString() });
      } catch {
        this.noteError.set('Enter a valid URL with a domain (for example https://docs.python.org).');
        return;
      }
    }
    this.noteBusy.set(true);
    this.noteError.set(null);
    this.noteSaved.set(null);
    try {
      const created = await firstValueFrom(
        this.notesApi.create({
          title: `Lesson ${lesson.number}: ${lesson.title}`.slice(0, 160),
          content: text,
          skill_name: course.skill,
          links,
        }),
      );
      this.lessonNotes.update((items) => [created, ...items]);
      this.noteDraft.set('');
      this.noteLink.set('');
      this.noteSaved.set('Note saved to your Path study notes.');
    } catch (error) {
      this.noteError.set(this.detail(error, 'We couldn’t save your note. Try again.'));
    } finally {
      this.noteBusy.set(false);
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
      void firstValueFrom(this.notesApi.list(course.skill))
        .then((notes) => this.lessonNotes.set(notes))
        .catch(() => this.lessonNotes.set([]));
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
