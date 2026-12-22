import { CommonModule } from '@angular/common';
import { HttpErrorResponse } from '@angular/common/http';
import { Component, DestroyRef, inject, signal } from '@angular/core';
import { takeUntilDestroyed } from '@angular/core/rxjs-interop';
import { EMPTY, Subject, catchError, map, of, switchMap } from 'rxjs';
import { AddressSearch } from '../../components/address-search/address-search';
import { AddressSuggestion } from '../../core/models/address-suggestion';
import { LocateResponse } from '../../core/models/locate-response';
import { ApiErrorService } from '../../core/services/api-error';
import { ClaimService } from '../../core/services/claim';

type ViewState =
  | 'idle'
  | 'loading'
  | 'matched'
  | 'not-found'
  | 'outside'
  | 'manual-referral'
  | 'unavailable'
  | 'error';

@Component({
  imports: [CommonModule, AddressSearch],
  selector: 'app-claim-matcher',
  styleUrl: './claim-matcher.css',
  templateUrl: './claim-matcher.html',
})
export class ClaimMatcher {
  private readonly claimService = inject(ClaimService);
  private readonly apiErrorService = inject(ApiErrorService);
  private readonly destroyRef = inject(DestroyRef);
  private readonly locateRequests = new Subject<string | null>();

  readonly state = signal<ViewState>('idle');
  readonly result = signal<LocateResponse | null>(null);
  readonly errorMessage = signal('');
  readonly maxRepairers = 3;

  constructor() {
    this.locateRequests
      .pipe(
        switchMap((address) => {
          if (address === null) {
            return EMPTY;
          }

          this.state.set('loading');
          this.result.set(null);
          this.errorMessage.set('');

          return this.claimService.locate({ address }).pipe(
            map((response) => ({ response })),
            catchError((error: HttpErrorResponse) => of({ error })),
          );
        }),
        takeUntilDestroyed(this.destroyRef),
      )
      .subscribe((outcome) => {
        if ('error' in outcome) {
          this.errorMessage.set(this.apiErrorService.getErrorMessage(outcome.error));
          this.state.set(
            outcome.error.status === 0 || outcome.error.status >= 500 ? 'unavailable' : 'error',
          );
          return;
        }

        this.setResult(outcome.response);
      });
  }

  locateAddress(suggestion: AddressSuggestion): void {
    this.locateRequests.next(suggestion.address);
  }

  clearResult(): void {
    this.result.set(null);
    this.errorMessage.set('');
    this.state.set('idle');
    this.locateRequests.next(null);
  }

  private setResult(response: LocateResponse): void {
    this.result.set(response);

    if (!response.address.matched || response.address.confidence <= 0) {
      this.state.set('not-found');
      return;
    }

    switch (response.zone.status) {
      case 'OUTSIDE':
        this.state.set('outside');
        break;
      case 'MANUAL_REFERRAL':
        this.state.set('manual-referral');
        break;
      default:
        this.state.set('matched');
    }
  }
}
