import {
  HttpClient,
  HttpErrorResponse,
  provideHttpClient,
  withInterceptors,
} from '@angular/common/http';
import { HttpTestingController, provideHttpClientTesting } from '@angular/common/http/testing';
import { TestBed } from '@angular/core/testing';
import { httpErrorInterceptor } from './http-error.interceptor';

describe('httpErrorInterceptor', () => {
  let http: HttpTestingController;
  let client: HttpClient;

  beforeEach(() => {
    TestBed.configureTestingModule({
      providers: [
        provideHttpClient(withInterceptors([httpErrorInterceptor])),
        provideHttpClientTesting(),
      ],
    });
    http = TestBed.inject(HttpTestingController);
    client = TestBed.inject(HttpClient);
  });

  afterEach(() => {
    http.verify();
    vi.restoreAllMocks();
  });

  it('passes successful responses through unchanged', () => {
    client.get<{ ok: boolean }>('/test').subscribe((response) => {
      expect(response).toEqual({ ok: true });
    });

    http.expectOne('/test').flush({ ok: true });
  });

  it('logs and rethrows failed responses', () => {
    const logError = vi.spyOn(console, 'error').mockImplementation(() => {});
    let responseError: HttpErrorResponse | undefined;

    client.get('/test').subscribe({
      error: (error) => {
        responseError = error;
      },
    });

    const request = http.expectOne('/test');
    request.flush({ error: 'failed' }, { status: 500, statusText: 'Error' });

    expect(responseError).toBeInstanceOf(HttpErrorResponse);
    expect(logError).toHaveBeenCalledWith(responseError);
  });
});
