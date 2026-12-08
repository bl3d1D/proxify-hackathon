import { HttpErrorResponse } from '@angular/common/http';
import { Component, computed, ElementRef, HostListener, inject, signal, viewChild } from '@angular/core';
import { firstValueFrom } from 'rxjs';

import { AgentStatus, whenLabel } from '../../services/path/path.models';
import { CareerMessage } from '../../services/chat/chat.models';
import { ChatService } from '../../services/chat/chat.service';
import { Button } from '../button/button';
import { Icon } from '../icon/icon';
import { Notice } from '../notice/notice';
import { Spinner } from '../spinner/spinner';

@Component({
  selector: 'app-career-chat',
  imports: [Button, Icon, Notice, Spinner],
  templateUrl: './career-chat.html',
  styleUrl: './career-chat.css',
})
export class CareerChat {
  private readonly chat = inject(ChatService);
  private readonly threadRef = viewChild<ElementRef<HTMLElement>>('thread');

  protected readonly open = signal(false);
  protected readonly loading = signal(false);
  protected readonly sending = signal(false);
  protected readonly loaded = signal(false);
  protected readonly agent = signal<AgentStatus | null>(null);
  protected readonly messages = signal<CareerMessage[]>([]);
  protected readonly draft = signal('');
  protected readonly error = signal<string | null>(null);
  protected readonly whenLabel = whenLabel;

  protected readonly starters = [
    'How do I move a skill from junior to expert?',
    'Should I deepen my current stack or learn a new one?',
    'Which career paths fit the skills I already use?',
  ];

  protected readonly canSend = computed(
    () => !this.sending() && this.draft().trim().length >= 2,
  );

  @HostListener('document:keydown.escape')
  protected onEscape(): void {
    if (this.open()) {
      this.close();
    }
  }

  protected toggle(): void {
    if (this.open()) {
      this.close();
      return;
    }
    this.open.set(true);
    if (!this.loaded()) {
      void this.loadHistory();
    } else {
      this.scrollToBottom();
    }
  }

  protected close(): void {
    this.open.set(false);
  }

  protected setDraft(value: string): void {
    this.draft.set(value);
    this.error.set(null);
  }

  protected useStarter(prompt: string): void {
    this.draft.set(prompt);
    void this.send(false);
  }

  protected onComposerKeydown(event: KeyboardEvent): void {
    if (event.key === 'Enter' && !event.shiftKey) {
      event.preventDefault();
      void this.send(false);
    }
  }

  protected agentSubtitle(status: AgentStatus): string {
    if (!status.enabled) {
      return 'Deterministic fallback mode';
    }
    if (status.provider_mode === 'custom_api') {
      return `Model: ${status.model}`;
    }
    return `Local Ollama (${status.model}) with fallback`;
  }

  protected async send(simulateFailure = false): Promise<void> {
    const text = this.draft().trim();
    if (text.length < 2 || this.sending()) {
      return;
    }
    this.sending.set(true);
    this.error.set(null);
    try {
      const reply = await firstValueFrom(
        this.chat.send({ message: text, simulate_failure: simulateFailure }),
      );
      this.messages.update((items) => [...items, reply.user_message, reply.assistant_message]);
      this.draft.set('');
      this.scrollToBottom();
    } catch (error) {
      this.error.set(this.detail(error, 'We couldn’t send your message. Try again.'));
    } finally {
      this.sending.set(false);
    }
  }

  protected async clearHistory(): Promise<void> {
    if (this.sending() || this.messages().length === 0) {
      return;
    }
    this.sending.set(true);
    this.error.set(null);
    try {
      await firstValueFrom(this.chat.clear());
      this.messages.set([]);
    } catch (error) {
      this.error.set(this.detail(error, 'We couldn’t clear this chat. Try again.'));
    } finally {
      this.sending.set(false);
    }
  }

  private async loadHistory(): Promise<void> {
    this.loading.set(true);
    this.error.set(null);
    try {
      const data = await firstValueFrom(this.chat.history());
      this.agent.set(data.agent);
      this.messages.set(data.messages);
      this.loaded.set(true);
      this.scrollToBottom();
    } catch (error) {
      this.error.set(this.detail(error, 'We couldn’t load career chat right now.'));
    } finally {
      this.loading.set(false);
    }
  }

  private scrollToBottom(): void {
    setTimeout(() => {
      const el = this.threadRef()?.nativeElement;
      if (el) {
        el.scrollTop = el.scrollHeight;
      }
    });
  }

  private detail(error: unknown, fallback: string): string {
    if (error instanceof HttpErrorResponse && typeof error.error?.detail === 'string') {
      return error.error.detail;
    }
    return fallback;
  }
}
