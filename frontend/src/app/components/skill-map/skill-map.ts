import { Component, input, output } from '@angular/core';

import { Button } from '../button/button';
import { Icon } from '../icon/icon';

export interface MapSkill {
  name: string;
}

export interface MapStop {
  key: string;
  name: string;
  level?: string;
  kind: string;
  reason: string;
  skillId: number | null;
  analysisId: number;
}

@Component({
  selector: 'app-skill-map',
  imports: [Button, Icon],
  templateUrl: './skill-map.html',
  styleUrl: './skill-map.css',
})
export class SkillMap {
  readonly here = input.required<MapSkill[]>();
  readonly stops = input.required<MapStop[]>();
  readonly remove = output<MapStop>();
}
