import { Component, input } from '@angular/core';

@Component({
  selector: 'app-logo',
  templateUrl: './logo.html',
  styleUrl: './logo.css',
  host: {
    '[style.width.px]': 'size()',
  },
})
export class Logo {
  readonly size = input(84);
}
