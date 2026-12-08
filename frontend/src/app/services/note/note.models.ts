export interface NoteLink {
  title: string;
  url: string;
}

export interface StudyNote {
  id: number;
  title: string;
  content: string;
  skill_name: string;
  links: NoteLink[];
  created_at: string;
  updated_at: string;
}

export interface StudyNoteWrite {
  title: string;
  content: string;
  skill_name: string;
  links: NoteLink[];
}
