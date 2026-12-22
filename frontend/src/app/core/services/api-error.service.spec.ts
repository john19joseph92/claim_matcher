import { HttpErrorResponse } from '@angular/common/http';
import { ApiErrorService } from './api-error';

describe('ApiErrorService', () => {
  const service = new ApiErrorService();

  it('prefers the API error message when provided', () => {
    const error = new HttpErrorResponse({
      status: 422,
      error: { error: 'Address is invalid.' },
    });

    expect(service.getErrorMessage(error)).toBe('Address is invalid.');
  });

  it('maps known statuses and falls back for unknown statuses', () => {
    const cases: Array<[number, string]> = [
      [0, 'Service unavailable.'],
      [400, 'Invalid request.'],
      [404, 'Resource not found.'],
      [500, 'Internal server error.'],
      [503, 'Unexpected error occurred.'],
    ];

    for (const [status, message] of cases) {
      expect(service.getErrorMessage(new HttpErrorResponse({ status }))).toBe(message);
    }
  });
});
