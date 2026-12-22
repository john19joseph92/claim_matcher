import { provideHttpClient } from '@angular/common/http';
import { HttpTestingController, provideHttpClientTesting } from '@angular/common/http/testing';
import { TestBed } from '@angular/core/testing';
import { environment } from '../../../environments/environment';
import { LocateRequest } from '../models/locate-request';
import { LocateResponse } from '../models/locate-response';
import { ClaimService } from './claim';

describe('ClaimService', () => {
  let service: ClaimService;
  let http: HttpTestingController;

  beforeEach(() => {
    TestBed.configureTestingModule({
      providers: [ClaimService, provideHttpClient(), provideHttpClientTesting()],
    });
    service = TestBed.inject(ClaimService);
    http = TestBed.inject(HttpTestingController);
  });

  afterEach(() => http.verify());

  it('posts the selected address and returns the locate response', () => {
    const requestBody: LocateRequest = {
      address: '1 Queen Street, Auckland',
    };
    const responseBody: LocateResponse = {
      address: {
        input: requestBody.address,
        matched: requestBody.address,
        confidence: 1,
      },
      location: { lat: -36.8485, lon: 174.7633 },
      zone: { status: 'MATCHED', id: 'CEN', name: 'Central Auckland' },
      repairers: [],
      requestId: 'request-1',
    };

    service.locate(requestBody).subscribe((response) => {
      expect(response).toEqual(responseBody);
    });

    const request = http.expectOne(`${environment.apiUrl}/v1/locate`);
    expect(request.request.method).toBe('POST');
    expect(request.request.body).toEqual(requestBody);
    request.flush(responseBody);
  });
});
