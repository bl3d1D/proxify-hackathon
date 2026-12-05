import { Component, input, output } from '@angular/core';

import { Button } from '../button/button';

export interface MapSkill {
  name: string;
  parent: string | null;
}

export interface MapStop {
  key: string;
  name: string;
  parent: string | null;
  kind: string;
  reason: string;
  skillId: number | null;
  analysisId: number;
}

@Component({
  selector: 'app-skill-map',
  imports: [Button],
  templateUrl: './skill-map.html',
  styleUrl: './skill-map.css',
})
export class SkillMap {
  readonly here = input.required<MapSkill[]>();
  readonly stops = input.required<MapStop[]>();
  readonly remove = output<MapStop>();
}
