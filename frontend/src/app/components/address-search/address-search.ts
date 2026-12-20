// import { Component } from '@angular/core';

// @Component({
//   imports: [],
//   selector: 'app-address-search',
//   styleUrl: './address-search.css',
//   templateUrl: './address-search.html',
// })
// export class AddressSearch {}





import {
  Component,
  DestroyRef,
  EventEmitter,
  Output,
  inject,
  signal
} from '@angular/core';

import {
  CommonModule
} from '@angular/common';

import {
  FormControl,
  ReactiveFormsModule,
  Validators
} from '@angular/forms';

import {
  MatFormFieldModule
} from '@angular/material/form-field';

import {
  MatInputModule
} from '@angular/material/input';

import {
  MatAutocompleteModule
} from '@angular/material/autocomplete';

import {
  MatButtonModule
} from '@angular/material/button';

import {
  MatIconModule
} from '@angular/material/icon';

import {
  MatProgressSpinnerModule
} from '@angular/material/progress-spinner';

import {
  distinctUntilChanged,
  finalize,
  of,
  switchMap,
  tap,
  catchError
} from 'rxjs';
import { timer } from 'rxjs';

import {
  takeUntilDestroyed
} from '@angular/core/rxjs-interop';

import { AddressService } from '../../core/services/address';
import { ApiErrorService } from '../../core/services/api-error';

import { AddressSuggestion } from '../../core/models/address-suggestion';

@Component({
  selector: 'app-address-search',
  standalone: true,
  imports: [
    CommonModule,
    ReactiveFormsModule,
    MatFormFieldModule,
    MatInputModule,
    MatAutocompleteModule,
    MatButtonModule,
    MatIconModule,
    MatProgressSpinnerModule
  ],
  templateUrl: './address-search.html',
  styleUrls: ['./address-search.css']
})
export class AddressSearch {

  private readonly addressService =
    inject(AddressService);

  private readonly apiErrorService =
    inject(ApiErrorService);

  private readonly destroyRef =
    inject(DestroyRef);

  @Output()
  addressSelected =
    new EventEmitter<AddressSuggestion>();

  @Output()
  selectionCleared =
    new EventEmitter<void>();

  readonly addressControl =
    new FormControl<string | AddressSuggestion>('', {
      nonNullable: true,
      validators: [
        Validators.required,
        Validators.minLength(3),
        Validators.maxLength(100)
      ]
    });

  readonly suggestions = signal<AddressSuggestion[]>([]);

  selectedAddress: AddressSuggestion | null = null;

  readonly loading = signal(false);

  readonly errorMessage = signal('');

  readonly hasSearched = signal(false);

  readonly selectionError = signal(false);

  constructor() {

    this.initializeSearch();

  }

  /**
   * Watches the textbox.
   */
  private initializeSearch(): void {

    this.addressControl.valueChanges
      .pipe(
        tap(() => {
          this.clearSelection();
          this.suggestions.set([]);
          this.loading.set(false);
          this.errorMessage.set('');
          this.hasSearched.set(false);
          this.selectionError.set(false);
        }),
        distinctUntilChanged(),
        switchMap(value => {
          if (typeof value !== 'string') {
            return of(null);
          }

          const query = value.trim();

          if (query.length < 3 || query.length > 100) {
            return of(null);
          }

          return timer(300).pipe(
            tap(() => {
              this.loading.set(true);
            }),
            switchMap(() =>
              this.addressService.searchAddresses(query).pipe(
                catchError(error => {
                  this.errorMessage.set(
                    this.apiErrorService.getErrorMessage(error)
                  );

                  return of({ results: [] });
                }),
                finalize(() => {
                  this.loading.set(false);
                })
              )
            ),
            tap(() => {
              this.hasSearched.set(true);
            })
          );
        }),
        takeUntilDestroyed(this.destroyRef)
      )
      .subscribe(response => {
        this.suggestions.set(response?.results ?? []);
      });
  }

  /**
   * User selected an address.
   */
  onOptionSelected(
    selected: AddressSuggestion
  ): void {
    this.selectedAddress = selected;
    this.suggestions.set([]);
    this.selectionError.set(false);

    this.addressControl.setValue(
      selected.address,
      {
        emitEvent: false
      }
    );
  }

  /**
   * Display text inside textbox.
   */
  displayAddress(
    address: AddressSuggestion | string | null
  ): string {
    if (typeof address === 'string') {
      return address;
    }

    return address?.address ?? '';
  }

  /**
   * Called when Locate button is pressed.
   */
  onSubmitClick(event: MouseEvent): void {
    event.preventDefault();
    this.submit();
  }

  submit(): void {

    if (!this.selectedAddress) {
      this.selectionError.set(true);
      this.addressControl.markAsTouched();
      return;
    }

    this.addressSelected.emit(
      this.selectedAddress
    );
  }

  /**
   * User typed again.
   * Previous results must disappear.
   */
  private clearSelection(): void {

    if (!this.selectedAddress) {

      return;

    }

    this.selectedAddress = null;
    this.selectionCleared.emit();
  }

  /**
   * Has a valid selected address?
   */
  get hasSelection(): boolean {

    return this.selectedAddress !== null;

  }

  /**
   * Disable Locate button.
   */
  get disableLocate(): boolean {

    return !this.hasSelection;

  }

}