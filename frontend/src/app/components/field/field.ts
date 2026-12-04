import { Component, input, output } from '@angular/core';

@Component({
  selector: 'app-field',
  templateUrl: './field.html',
  styleUrl: './field.css',
  host: {
    '[class.grow]': 'grow()',
  },
})
export class Field {
  readonly label = input.required<string>();
  readonly type = input('text');
  readonly value = input<string | number>('');
  readonly placeholder = input('');
  readonly autocomplete = input<string | null>(null);
  readonly maxlength = input<number | null>(null);
  readonly min = input<number | null>(null);
  readonly max = input<number | null>(null);
  readonly step = input<number | null>(null);
  readonly grow = input(false);
  readonly changed = output<string>();

  protected emit(event: Event): void {
    this.changed.emit((event.target as HTMLInputElement).value);
  }
}
