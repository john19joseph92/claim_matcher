import { Injectable } from '@angular/core';

import { HttpErrorResponse } from '@angular/common/http';

@Injectable({
  providedIn: 'root'
})
export class ApiErrorService {

  getErrorMessage(
    error: HttpErrorResponse
  ): string {

    if (error.error?.error) {
      return error.error.error;
    }

    switch (error.status) {

      case 0:
        return 'Service unavailable.';

      case 400:
        return 'Invalid request.';

      case 404:
        return 'Resource not found.';

      case 500:
        return 'Internal server error.';

      default:
        return 'Unexpected error occurred.';
    }

  }

}