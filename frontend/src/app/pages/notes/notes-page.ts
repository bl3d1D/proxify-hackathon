import { HttpErrorResponse } from '@angular/common/http';
import { Component, computed, effect, inject, input, signal } from '@angular/core';
import { firstValueFrom } from 'rxjs';

import { Button } from '../../components/button/button';
import { Card } from '../../components/card/card';
import { Field } from '../../components/field/field';
import { Icon } from '../../components/icon/icon';
import { Notice } from '../../components/notice/notice';
import { Spinner } from '../../components/spinner/spinner';
import { NoteLink, StudyNote } from '../../services/note/note.models';
import { NoteService } from '../../services/note/note.service';
import { whenLabel } from '../../services/path/path.models';
import { SessionService } from '../../services/session/session.service';

@Component({
  selector: 'app-notes-page',
  imports: [Button, Card, Field, Icon, Notice, Spinner],
  templateUrl: './notes-page.html',
  styleUrl: './notes-page.css',
})
export class NotesPage {
  private readonly notesApi = inject(NoteService);
  protected readonly session = inject(SessionService);

  readonly filterSkill = input<string>('');

  protected readonly ready = signal(false);
  protected readonly busy = signal(false);
  protected readonly notes = signal<StudyNote[]>([]);
  protected readonly query = signal('');
  protected readonly editing = signal(false);
  protected readonly editId = signal<number | null>(null);
  protected readonly title = signal('');
  protected readonly skillName = signal('');
  protected readonly content = signal('');
  protected readonly links = signal<NoteLink[]>([]);
  protected readonly linkTitle = signal('');
  protected readonly linkUrl = signal('');
  protected readonly linkError = signal<string | null>(null);
  protected readonly notice = signal<string | null>(null);
  protected readonly error = signal<string | null>(null);
  protected readonly whenLabel = whenLabel;

  protected readonly canSave = computed(
    () => !this.busy() && this.title().trim().length > 0,
  );

  constructor() {
    effect(() => {
      const skill = this.filterSkill().trim();
      if (skill) {
        this.query.set(skill);
        this.editing.set(false);
        void this.load();
      }
    });
    void this.load();
  }

  protected openNew(): void {
    this.editId.set(null);
    this.title.set('');
    this.skillName.set('');
    this.content.set('');
    this.links.set([]);
    this.linkTitle.set('');
    this.linkUrl.set('');
    this.linkError.set(null);
    this.error.set(null);
    this.notice.set(null);
    this.editing.set(true);
  }

  protected openEdit(note: StudyNote): void {
    this.editId.set(note.id);
    this.title.set(note.title);
    this.skillName.set(note.skill_name);
    this.content.set(note.content);
    this.links.set(note.links.map((link) => ({ ...link })));
    this.linkTitle.set('');
    this.linkUrl.set('');
    this.linkError.set(null);
    this.error.set(null);
    this.notice.set(null);
    this.editing.set(true);
  }

  protected cancelEdit(): void {
    this.editing.set(false);
    this.editId.set(null);
    this.linkError.set(null);
    this.error.set(null);
  }

  protected addLink(): void {
    const rawUrl = this.linkUrl().trim();
    if (!rawUrl) {
      this.linkError.set('Enter a link starting with https:// or http://.');
      return;
    }
    if (/\s/.test(rawUrl)) {
      this.linkError.set('Links cannot contain spaces.');
      return;
    }
    const normalized = /^https?:\/\//i.test(rawUrl) ? rawUrl : `https://${rawUrl}`;
    let parsed: URL;
    try {
      parsed = new URL(normalized);
      const validHost =
        /^(localhost|(\d{1,3}\.){3}\d{1,3}|([a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?\.)+[a-z]{2,63})$/i.test(
          parsed.hostname,
        );
      if ((parsed.protocol !== 'http:' && parsed.protocol !== 'https:') || !validHost) {
        throw new Error('bad url');
      }
    } catch {
      this.linkError.set('Enter a valid URL with a domain (for example https://react.dev/learn).');
      return;
    }
    const label = this.linkTitle().trim() || parsed.hostname;
    this.links.update((items) => [...items, { title: label, url: parsed.toString() }]);
    this.linkTitle.set('');
    this.linkUrl.set('');
    this.linkError.set(null);
  }

  protected removeLink(index: number): void {
    this.links.update((items) => items.filter((_, itemIndex) => itemIndex !== index));
  }

  protected async search(): Promise<void> {
    await this.load();
  }

  protected async clearSearch(): Promise<void> {
    this.query.set('');
    await this.load();
  }

  protected async save(): Promise<void> {
    if (!this.canSave()) {
      return;
    }
    if (this.linkUrl().trim()) {
      this.addLink();
      if (this.linkError()) {
        return;
      }
    }
    this.busy.set(true);
    this.error.set(null);
    this.notice.set(null);
    const payload = {
      title: this.title().trim(),
      content: this.content().trim(),
      skill_name: this.skillName().trim(),
      links: this.links(),
    };
    try {
      const id = this.editId();
      if (id === null) {
        await firstValueFrom(this.notesApi.create(payload));
        this.notice.set('Note saved.');
      } else {
        await firstValueFrom(this.notesApi.update(id, payload));
        this.notice.set('Note updated.');
      }
      this.editing.set(false);
      this.editId.set(null);
      await this.load();
    } catch (error) {
      this.error.set(this.detail(error, 'We couldn’t save this note. Try again.'));
    } finally {
      this.busy.set(false);
    }
  }

  protected async remove(note: StudyNote): Promise<void> {
    this.busy.set(true);
    this.error.set(null);
    this.notice.set(null);
    try {
      await firstValueFrom(this.notesApi.remove(note.id));
      this.notes.update((items) => items.filter((item) => item.id !== note.id));
      if (this.editId() === note.id) {
        this.editing.set(false);
        this.editId.set(null);
      }
      this.notice.set(`Removed “${note.title}”.`);
    } catch (error) {
      this.error.set(this.detail(error, 'We couldn’t remove this note. Try again.'));
    } finally {
      this.busy.set(false);
    }
  }

  private async load(): Promise<void> {
    this.error.set(null);
    try {
      this.notes.set(await firstValueFrom(this.notesApi.list(this.query())));
    } catch (error) {
      this.error.set(this.detail(error, 'We couldn’t load your notes right now.'));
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
