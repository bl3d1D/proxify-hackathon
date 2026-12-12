import { HttpClient } from '@angular/common/http';
import { inject, Injectable } from '@angular/core';
import { Observable } from 'rxjs';

import { AuthService } from '../auth/auth.service';
import { StudyNote, StudyNoteWrite } from './note.models';

@Injectable({ providedIn: 'root' })
export class NoteService {
  private readonly http = inject(HttpClient);
  private readonly auth = inject(AuthService);

  list(query = ''): Observable<StudyNote[]> {
    const trimmed = query.trim();
    const suffix = trimmed ? `?q=${encodeURIComponent(trimmed)}` : '';
    return this.http.get<StudyNote[]>(`/api/notes${suffix}`, this.options());
  }

  create(body: StudyNoteWrite): Observable<StudyNote> {
    return this.http.post<StudyNote>('/api/notes', body, this.options());
  }

  update(noteId: number, body: StudyNoteWrite): Observable<StudyNote> {
    return this.http.patch<StudyNote>(`/api/notes/${noteId}`, body, this.options());
  }

  remove(noteId: number): Observable<void> {
    return this.http.delete<void>(`/api/notes/${noteId}`, this.options());
  }

  private options(): { headers?: { Authorization: string } } {
    const token = this.auth.token();
    if (!token) {
      return {};
    }
    return { headers: { Authorization: `Bearer ${token}` } };
  }
}
