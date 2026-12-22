import { HttpErrorResponse } from '@angular/common/http';
import { ComponentFixture, TestBed } from '@angular/core/testing';
import { of, throwError } from 'rxjs';
import { AddressService } from '../../core/services/address';
import { AddressSuggestion } from '../../core/models/address-suggestion';
import { AddressSearch } from './address-search';

describe('AddressSearch', () => {
  let component: AddressSearch;
  let fixture: ComponentFixture<AddressSearch>;
  let searchedAddresses: string[];
  let searchError: HttpErrorResponse | null;
  let searchResults: AddressSuggestion[];

  beforeEach(async () => {
    searchedAddresses = [];
    searchError = null;
    searchResults = [];

    await TestBed.configureTestingModule({
      imports: [AddressSearch],
      providers: [
        {
          provide: AddressService,
          useValue: {
            searchAddresses: (address: string) => {
              searchedAddresses.push(address);
              if (searchError) {
                return throwError(() => searchError);
              }
              return of({ results: searchResults });
            },
          },
        },
      ],
    }).compileComponents();

    fixture = TestBed.createComponent(AddressSearch);
    component = fixture.componentInstance;
    fixture.detectChanges();
    await fixture.whenStable();
  });

  afterEach(() => vi.useRealTimers());

  it('should create', () => {
    expect(component).toBeTruthy();
  });

  it('clears the previous selection as soon as the address changes', () => {
    const previous: AddressSuggestion = {
      id: '2340690',
      address: '17 Fantail Place, Avondale, Auckland',
    };
    const cleared = vi.spyOn(component.selectionCleared, 'emit');
    component.selectedAddress = previous;

    component.addressControl.setValue('18 Fantail Place');

    expect(component.selectedAddress).toBeNull();
    expect(cleared).toHaveBeenCalledOnce();
  });

  it('validates the maximum address length', () => {
    component.addressControl.setValue('a'.repeat(101));

    expect(component.addressControl.hasError('maxlength')).toBe(true);
  });

  it('does not search for a query shorter than three characters', async () => {
    vi.useFakeTimers();
    component.addressControl.setValue('ab');
    await vi.advanceTimersByTimeAsync(300);

    expect(searchedAddresses).toEqual([]);
    expect(component.hasSearched()).toBe(false);
  });

  it('loads suggestions after the debounce interval', async () => {
    vi.useFakeTimers();
    searchResults = [{ id: '1', address: '1 Queen Street, Auckland' }];

    component.addressControl.setValue('Queen');
    await vi.advanceTimersByTimeAsync(300);

    expect(searchedAddresses).toEqual(['Queen']);
    expect(component.suggestions()).toEqual(searchResults);
    expect(component.hasSearched()).toBe(true);
    expect(component.loading()).toBe(false);
  });

  it('shows API errors and clears loading after a failed search', async () => {
    vi.useFakeTimers();
    searchError = new HttpErrorResponse({
      status: 503,
      error: { error: 'Search service unavailable.' },
    });

    component.addressControl.setValue('Queen Street');
    await vi.advanceTimersByTimeAsync(300);

    expect(searchedAddresses).toEqual(['Queen Street']);
    expect(component.errorMessage()).toBe('Search service unavailable.');
    expect(component.loading()).toBe(false);
  });

  it('does not search when autocomplete writes a suggestion object to the control', () => {
    const selected: AddressSuggestion = {
      id: '2340690',
      address: '17 Fantail Place, Avondale, Auckland',
    };

    expect(() => component.addressControl.setValue(selected)).not.toThrow();
    expect(searchedAddresses).toEqual([]);
  });

  it('keeps the Find repairers button alongside the address when no results appear', () => {
    component.hasSearched.set(true);
    fixture.detectChanges();

    const form = fixture.nativeElement.querySelector('form') as HTMLFormElement;
    const fields = form.querySelector('.address-fields') as HTMLDivElement;
    const message = fields.querySelector('.inline-message');
    const button = form.querySelector('button[type="submit"]');

    expect(message?.textContent).toContain('No matching addresses found');
    expect(fields.contains(message)).toBe(true);
    expect(button?.parentElement).toBe(form);
  });

  it('puts a selected suggestion in the textbox and submits it', async () => {
    const selected: AddressSuggestion = {
      id: '2340690',
      address: '17 Fantail Place, Avondale, Auckland',
    };
    const emitted = vi.spyOn(component.addressSelected, 'emit');

    component.onOptionSelected(selected);
    fixture.detectChanges();
    await fixture.whenStable();

    const input = fixture.nativeElement.querySelector('input') as HTMLInputElement;
    expect(input.value).toBe(selected.address);

    component.submit();

    expect(emitted).toHaveBeenCalledWith(selected);
  });

  it('requires a selected suggestion before submitting', () => {
    const emitted = vi.spyOn(component.addressSelected, 'emit');

    component.submit();

    expect(component.selectionError()).toBe(true);
    expect(emitted).not.toHaveBeenCalled();
  });

  it('formats either string or suggestion values for the input', () => {
    const selected: AddressSuggestion = {
      id: '1',
      address: '1 Queen Street, Auckland',
    };

    expect(component.displayAddress('Raw input')).toBe('Raw input');
    expect(component.displayAddress(selected)).toBe(selected.address);
    expect(component.displayAddress(null)).toBe('');
  });
});
