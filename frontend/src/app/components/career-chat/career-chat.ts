import { HttpErrorResponse } from '@angular/common/http';
import {
  Component,
  ElementRef,
  computed,
  effect,
  inject,
  signal,
  viewChild,
} from '@angular/core';
import { Router } from '@angular/router';
import { firstValueFrom } from 'rxjs';

import { AgentStatus, CareerChatMessage } from '../../services/path/path.models';
import { PathService } from '../../services/path/path.service';
import { SessionService } from '../../services/session/session.service';

@Component({
  selector: 'app-career-chat',
  templateUrl: './career-chat.html',
  styleUrl: './career-chat.css',
})
export class CareerChat {
  private readonly paths = inject(PathService);
  private readonly router = inject(Router);
  private readonly session = inject(SessionService);

  private readonly threadEl = viewChild<ElementRef<HTMLDivElement>>('thread');

  protected readonly open = signal(false);
  protected readonly busy = signal(false);
  protected readonly draft = signal('');
  protected readonly error = signal<string | null>(null);
  protected readonly status = signal<AgentStatus | null>(null);
  protected readonly messages = signal<CareerChatMessage[]>([]);

  protected readonly prompts = [
    'What should I focus on next?',
    'How do my current skills transfer to my goal?',
    'Is my weekly study pace realistic?',
  ];

  protected readonly canSend = computed(
    () => !this.busy() && this.draft().trim().length > 0,
  );

  protected readonly subtitle = computed(() => 'Discuss your goals, skills, and next steps');

  constructor() {
    effect(() => {
      if (!this.session.user()) {
        this.messages.set([]);
        this.open.set(false);
        this.error.set(null);
      }
    });

    effect(() => {
      this.messages();
      this.busy();
      const el = this.threadEl()?.nativeElement;
      if (el) {
        queueMicrotask(() => {
          el.scrollTop = el.scrollHeight;
        });
      }
    });
  }

  protected toggle(): void {
    const next = !this.open();
    this.open.set(next);
    if (next && !this.status()) {
      void firstValueFrom(this.paths.agentStatus())
        .then((res) => this.status.set(res))
        .catch(() => null);
    }
  }

  protected close(): void {
    this.open.set(false);
  }

  protected clear(): void {
    if (this.busy()) {
      return;
    }
    this.messages.set([]);
    this.error.set(null);
  }

  protected setDraft(value: string): void {
    this.draft.set(value);
    this.error.set(null);
  }

  protected onKeydown(event: KeyboardEvent): void {
    if (event.key === 'Enter' && !event.shiftKey) {
      event.preventDefault();
      void this.send();
    }
  }

  protected usePrompt(text: string): void {
    this.draft.set(text);
    void this.send();
  }

  protected async send(): Promise<void> {
    const content = this.draft().trim();
    if (!content || this.busy()) {
      return;
    }

    const updated: CareerChatMessage[] = [
      ...this.messages(),
      { role: 'user', content },
    ];
    this.messages.set(updated);
    this.draft.set('');
    this.busy.set(true);
    this.error.set(null);

    try {
      const response = await firstValueFrom(
        this.paths.careerChat({
          messages: updated.map((msg) => ({ role: msg.role, content: msg.content })),
          current_route: this.router.url,
        }),
      );
      this.messages.update((items) => [
        ...items,
        {
          role: 'assistant',
          content: response.reply,
          source: response.source,
          model: response.model,
          fallbackReason: response.fallback_reason,
        },
      ]);
    } catch (err) {
      this.error.set(this.detail(err));
    } finally {
      this.busy.set(false);
    }
  }

  private detail(error: unknown): string {
    if (error instanceof HttpErrorResponse && typeof error.error?.detail === 'string') {
      return error.error.detail;
    }
    return 'Could not reach the career coach right now. Try again.';
  }
}
