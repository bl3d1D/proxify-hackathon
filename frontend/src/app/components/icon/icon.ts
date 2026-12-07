import { Component, input } from '@angular/core';

export type IconName =
  | 'plus'
  | 'x'
  | 'check'
  | 'arrow-left'
  | 'arrow-right'
  | 'bookmark'
  | 'calendar'
  | 'shift'
  | 'play'
  | 'again'
  | 'logout';

@Component({
  selector: 'app-icon',
  templateUrl: './icon.html',
  styleUrl: './icon.css',
  host: {
    '[class.sm]': 'size() === "sm"',
  },
})
export class Icon {
  readonly name = input.required<IconName>();
  readonly size = input<'sm' | 'md'>('md');
}
