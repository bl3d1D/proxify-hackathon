import { Component, input } from '@angular/core';

@Component({
  selector: 'app-spinner',
  templateUrl: './spinner.html',
  styleUrl: './spinner.css',
  host: {
    '[class.compact]': 'compact()',
  },
})
export class Spinner {
  readonly label = input.required<string>();
  readonly compact = input(false);
}
