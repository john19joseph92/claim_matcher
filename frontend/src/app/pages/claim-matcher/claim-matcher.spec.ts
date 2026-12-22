import { HttpErrorResponse } from '@angular/common/http';
import { ComponentFixture, TestBed } from '@angular/core/testing';
import { By } from '@angular/platform-browser';
import { NEVER, Observable, of, throwError } from 'rxjs';
import { AddressSearch } from '../../components/address-search/address-search';
import { LocateRequest } from '../../core/models/locate-request';
import { LocateResponse } from '../../core/models/locate-response';
import { ClaimService } from '../../core/services/claim';
import { ClaimMatcher } from './claim-matcher';

describe('ClaimMatcher', () => {
  let component: ClaimMatcher;
  let fixture: ComponentFixture<ClaimMatcher>;
  let response: LocateResponse;
  let locateRequests: LocateRequest[];
  let locateResult: Observable<LocateResponse> | null;

  beforeEach(async () => {
    locateRequests = [];
    response = {
      address: {
        confidence: 1,
        input: '17 Fantail Place, Avondale, Auckland',
        matched: '17 Fantail Place, Avondale, Auckland',
      },
      location: { lat: -36.900431, lon: 174.693666 },
      repairers: [{ id: 'R010', name: 'Avondale Auto Repairs', distanceKm: 0.6 }],
      requestId: 'request-1',
      zone: { id: 'CEN', name: 'Central Auckland', status: 'MATCHED' },
    };
    locateResult = null;

    await TestBed.configureTestingModule({
      imports: [ClaimMatcher],
      providers: [
        {
          provide: ClaimService,
          useValue: {
            locate: (request: LocateRequest) => {
              locateRequests.push(request);
              return locateResult ?? of(response);
            },
          },
        },
      ],
    }).compileComponents();

    fixture = TestBed.createComponent(ClaimMatcher);
    component = fixture.componentInstance;
    await fixture.whenStable();
  });

  it('should create', () => {
    expect(component).toBeTruthy();
  });

  it('shows the locate result and clears it when the address changes', () => {
    component.locateAddress({
      id: '2340690',
      address: '17 Fantail Place, Avondale, Auckland',
    });

    expect(component.state()).toBe('matched');
    expect(component.result()?.repairers[0].name).toBe('Avondale Auto Repairs');
    expect(locateRequests).toEqual([{ address: '17 Fantail Place, Avondale, Auckland' }]);

    component.clearResult();

    expect(component.state()).toBe('idle');
    expect(component.result()).toBeNull();
  });

  it('calls locate when the Find repairers button is clicked for a selected suggestion', async () => {
    fixture.detectChanges();
    await fixture.whenStable();

    const search = fixture.debugElement.query(By.directive(AddressSearch))
      .componentInstance as AddressSearch;
    const selected = {
      id: '2340690',
      address: '17 Fantail Place, Avondale, Auckland',
    };
    search.onOptionSelected(selected);
    fixture.detectChanges();
    await fixture.whenStable();

    const button = fixture.nativeElement.querySelector(
      'app-address-search button[type="submit"]',
    ) as HTMLButtonElement;
    button.click();
    fixture.detectChanges();
    await fixture.whenStable();

    expect(locateRequests).toEqual([{ address: selected.address }]);
  });

  it('shows an address not found state for an unmatched response', () => {
    response = {
      ...response,
      address: { ...response.address, matched: null, confidence: 0 },
      location: { lat: 0, lon: 0 },
      repairers: [],
    };

    component.locateAddress({
      id: 'none',
      address: 'Nonexistent address',
    });

    expect(component.state()).toBe('not-found');
  });

  it('distinguishes outside-zone and manual-referral results', () => {
    response = {
      ...response,
      zone: { status: 'OUTSIDE' },
      repairers: [],
    };
    component.locateAddress({ id: 'outside', address: 'Outside address' });
    expect(component.state()).toBe('outside');

    response = {
      ...response,
      zone: { status: 'MANUAL_REFERRAL' },
    };
    component.locateAddress({ id: 'referral', address: 'Referral address' });
    expect(component.state()).toBe('manual-referral');
  });

  it('shows loading and clears an earlier result while a request is pending', () => {
    component.locateAddress({
      id: 'first',
      address: 'First address',
    });
    expect(component.state()).toBe('matched');

    locateResult = NEVER;
    component.locateAddress({
      id: 'second',
      address: 'Second address',
    });

    expect(component.state()).toBe('loading');
    expect(component.result()).toBeNull();

    component.clearResult();
    expect(component.state()).toBe('idle');
  });

  it('treats network and server failures as unavailable', () => {
    for (const status of [0, 503]) {
      locateResult = throwError(
        () =>
          new HttpErrorResponse({
            status,
            error: { error: 'Locate service unavailable.' },
          }),
      );

      component.locateAddress({
        id: `failure-${status}`,
        address: 'Address to locate',
      });

      expect(component.state()).toBe('unavailable');
      expect(component.errorMessage()).toBe('Locate service unavailable.');
    }
  });

  it('shows request errors separately from server failures', () => {
    locateResult = throwError(
      () =>
        new HttpErrorResponse({
          status: 400,
          error: { error: 'Invalid address.' },
        }),
    );

    component.locateAddress({
      id: 'invalid',
      address: 'Invalid address',
    });

    expect(component.state()).toBe('error');
    expect(component.errorMessage()).toBe('Invalid address.');
  });

  it('renders no more than three recommended repairers', () => {
    response = {
      ...response,
      repairers: [
        { id: 'R1', name: 'Repairer 1', distanceKm: 1 },
        { id: 'R2', name: 'Repairer 2', distanceKm: 2 },
        { id: 'R3', name: 'Repairer 3', distanceKm: 3 },
        { id: 'R4', name: 'Repairer 4', distanceKm: 4 },
      ],
    };
    component.locateAddress({ id: 'many', address: 'Some address' });
    fixture.detectChanges();

    expect(component.state()).toBe('matched');
    expect(component.result()?.repairers).toHaveLength(4);
    expect(fixture.nativeElement.querySelectorAll('.repairer-list li')).toHaveLength(3);
  });
});
