import { provideHttpClient } from '@angular/common/http';
import { HttpTestingController, provideHttpClientTesting } from '@angular/common/http/testing';
import { TestBed } from '@angular/core/testing';

import { AuthService } from '../auth/auth.service';
import { NoteService } from './note.service';

describe('NoteService', () => {
  let service: NoteService;
  let http: HttpTestingController;

  beforeEach(() => {
    localStorage.clear();
    TestBed.configureTestingModule({
      providers: [provideHttpClient(), provideHttpClientTesting()],
    });
    service = TestBed.inject(NoteService);
    TestBed.inject(AuthService).remember('signed-jwt');
    http = TestBed.inject(HttpTestingController);
  });

  afterEach(() => {
    http.verify();
    localStorage.clear();
  });

  it('lists, searches, creates, updates, and deletes study notes', () => {
    service.list('react').subscribe();
    const list = http.expectOne('/api/notes?q=react');
    expect(list.request.method).toBe('GET');
    expect(list.request.headers.get('Authorization')).toBe('Bearer signed-jwt');
    list.flush([]);

    const payload = {
      title: 'React profiler',
      content: 'Measure before memoizing.',
      skill_name: 'React.js',
      links: [{ title: 'React docs', url: 'https://react.dev' }],
    };
    service.create(payload).subscribe();
    const created = http.expectOne('/api/notes');
    expect(created.request.method).toBe('POST');
    expect(created.request.body).toEqual(payload);
    created.flush({ id: 5, ...payload, created_at: '', updated_at: '' });

    service.update(5, payload).subscribe();
    const updated = http.expectOne('/api/notes/5');
    expect(updated.request.method).toBe('PATCH');
    updated.flush({ id: 5, ...payload, created_at: '', updated_at: '' });

    service.remove(5).subscribe();
    const removed = http.expectOne('/api/notes/5');
    expect(removed.request.method).toBe('DELETE');
    removed.flush(null);
  });
});
