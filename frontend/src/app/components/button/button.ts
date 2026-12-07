import { Component, input } from '@angular/core';

export type ButtonVariant = 'primary' | 'ghost' | 'chip' | 'ink' | 'text' | 'danger' | 'quiet';

@Component({
  selector: 'app-button',
  templateUrl: './button.html',
  styleUrl: './button.css',
  host: {
    '[class.block]': 'block()',
  },
})
export class Button {
  readonly type = input<'button' | 'submit'>('button');
  readonly variant = input<ButtonVariant>('primary');
  readonly disabled = input(false);
  readonly block = input(false);
  readonly icon = input(false);
  readonly label = input('');
  readonly title = input('');
}
