import { HttpClient } from '@angular/common/http';
import { inject, Injectable } from '@angular/core';
import { Observable } from 'rxjs';

import { AuthService } from '../auth/auth.service';
import { CareerChatHistory, CareerChatReply, CareerChatSend } from './chat.models';

@Injectable({ providedIn: 'root' })
export class ChatService {
  private readonly http = inject(HttpClient);
  private readonly auth = inject(AuthService);

  history(): Observable<CareerChatHistory> {
    return this.http.get<CareerChatHistory>('/api/career-chat/messages', this.options());
  }

  send(body: CareerChatSend): Observable<CareerChatReply> {
    return this.http.post<CareerChatReply>('/api/career-chat/messages', body, this.options());
  }

  clear(): Observable<void> {
    return this.http.delete<void>('/api/career-chat/messages', this.options());
  }

  private options(): { headers?: { Authorization: string } } {
    const token = this.auth.token();
    if (!token) {
      return {};
    }
    return { headers: { Authorization: `Bearer ${token}` } };
  }
}
