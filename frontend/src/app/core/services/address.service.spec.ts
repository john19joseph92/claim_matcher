import { provideHttpClient } from '@angular/common/http';
import { HttpTestingController, provideHttpClientTesting } from '@angular/common/http/testing';
import { TestBed } from '@angular/core/testing';
import { environment } from '../../../environments/environment';
import { AddressService } from './address';

describe('AddressService', () => {
  let service: AddressService;
  let http: HttpTestingController;

  beforeEach(() => {
    TestBed.configureTestingModule({
      providers: [AddressService, provideHttpClient(), provideHttpClientTesting()],
    });
    service = TestBed.inject(AddressService);
    http = TestBed.inject(HttpTestingController);
  });

  afterEach(() => http.verify());

  it('requests address suggestions with query and custom limit', () => {
    service.searchAddresses('Queen Street', 5).subscribe((response) => {
      expect(response.results).toEqual([{ id: '1', address: '1 Queen Street, Auckland' }]);
    });

    const request = http.expectOne(
      `${environment.apiUrl}/v1/address/search?address=Queen%20Street&limit=5`,
    );
    expect(request.request.method).toBe('GET');
    request.flush({
      results: [{ id: '1', address: '1 Queen Street, Auckland' }],
    });
  });

  it('uses the default result limit', () => {
    service.searchAddresses('Auckland').subscribe();

    const request = http.expectOne(
      `${environment.apiUrl}/v1/address/search?address=Auckland&limit=10`,
    );
    request.flush({ results: [] });
  });
});
