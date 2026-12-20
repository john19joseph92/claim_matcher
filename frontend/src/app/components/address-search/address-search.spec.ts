import { ComponentFixture, TestBed } from '@angular/core/testing';
import { of } from 'rxjs';
import { AddressService } from '../../core/services/address';
import { AddressSuggestion } from '../../core/models/address-suggestion';
import { AddressSearch } from './address-search';

describe('AddressSearch', () => {
  let component: AddressSearch;
  let fixture: ComponentFixture<AddressSearch>;
  let searchedAddresses: string[];

  beforeEach(async () => {
    searchedAddresses = [];

    await TestBed.configureTestingModule({
      imports: [AddressSearch],
      providers: [
        {
          provide: AddressService,
          useValue: {
            searchAddresses: (address: string) => {
              searchedAddresses.push(address);
              return of({ results: [] });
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
});
