import { provideHttpClient } from '@angular/common/http';
import { HttpTestingController, provideHttpClientTesting } from '@angular/common/http/testing';
import { TestBed } from '@angular/core/testing';

import { AuthService } from '../auth/auth.service';
import { ChatService } from './chat.service';

describe('ChatService', () => {
  let service: ChatService;
  let http: HttpTestingController;

  beforeEach(() => {
    localStorage.clear();
    TestBed.configureTestingModule({
      providers: [provideHttpClient(), provideHttpClientTesting()],
    });
    service = TestBed.inject(ChatService);
    TestBed.inject(AuthService).remember('signed-jwt');
    http = TestBed.inject(HttpTestingController);
  });

  afterEach(() => {
    http.verify();
    localStorage.clear();
  });

  it('loads, sends, and clears career chat messages with bearer auth', () => {
    service.history().subscribe();
    const list = http.expectOne('/api/career-chat/messages');
    expect(list.request.method).toBe('GET');
    expect(list.request.headers.get('Authorization')).toBe('Bearer signed-jwt');
    list.flush({
      agent: { enabled: true, provider_mode: 'local_open_source', model: 'qwen2.5:7b' },
      messages: [],
    });

    service.send({ message: 'Should I upskill React to expert?' }).subscribe();
    const sent = http.expectOne('/api/career-chat/messages');
    expect(sent.request.method).toBe('POST');
    expect(sent.request.body).toEqual({ message: 'Should I upskill React to expert?' });
    sent.flush({
      user_message: { id: 1, role: 'user', content: 'Should I upskill React to expert?' },
      assistant_message: { id: 2, role: 'assistant', content: 'Focus on architecture.' },
    });

    service.clear().subscribe();
    const cleared = http.expectOne('/api/career-chat/messages');
    expect(cleared.request.method).toBe('DELETE');
    cleared.flush(null);
  });
});
