import { Component, input, output } from '@angular/core';

@Component({
  selector: 'app-steps',
  templateUrl: './steps.html',
  styleUrl: './steps.css',
})
export class Steps {
  readonly labels = input.required<string[]>();
  readonly current = input.required<number>();
  readonly furthest = input(0);
  readonly chosen = output<number>();
}
