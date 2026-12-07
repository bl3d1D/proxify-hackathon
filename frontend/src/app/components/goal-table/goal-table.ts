import { Component, input, output } from '@angular/core';

import { Button } from '../button/button';
import { Icon } from '../icon/icon';
import { MapStop } from '../skill-map/skill-map';

export interface GoalRow {
  id: number;
  title: string;
  starts: string[];
  stops: MapStop[];
}

@Component({
  selector: 'app-goal-table',
  imports: [Button, Icon],
  templateUrl: './goal-table.html',
  styleUrl: './goal-table.css',
})
export class GoalTable {
  readonly rows = input.required<GoalRow[]>();
  readonly remove = output<MapStop>();
}
