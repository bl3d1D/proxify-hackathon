import { TestBed } from '@angular/core/testing';
import { provideRouter, Router, UrlTree } from '@angular/router';

import { AuthService } from '../../services/auth/auth.service';
import { authGuard } from './auth.guard';

describe('authGuard', () => {
  beforeEach(() => {
    localStorage.clear();
    TestBed.configureTestingModule({
      providers: [provideRouter([])],
    });
  });

  afterEach(() => {
    localStorage.clear();
  });

  it('lets a signed-in visitor through', () => {
    TestBed.inject(AuthService).remember('signed-jwt');

    const allowed = TestBed.runInInjectionContext(() => authGuard(...guardArgs()));

    expect(allowed).toBe(true);
  });

  it('sends a signed-out visitor back to the account screen', () => {
    const decision = TestBed.runInInjectionContext(() => authGuard(...guardArgs()));

    expect(decision).toBeInstanceOf(UrlTree);
    expect(TestBed.inject(Router).serializeUrl(decision as UrlTree)).toBe('/');
  });
});

function guardArgs(): Parameters<typeof authGuard> {
  return [{} as never, {} as never];
}
