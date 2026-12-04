import { Component, input } from '@angular/core';

@Component({
  selector: 'app-notice',
  templateUrl: './notice.html',
  styleUrl: './notice.css',
})
export class Notice {
  readonly tone = input<'danger' | 'ok'>('ok');
}
