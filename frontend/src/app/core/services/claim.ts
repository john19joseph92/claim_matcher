import { Injectable, inject } from '@angular/core';

import { HttpClient } from '@angular/common/http';

import { Observable } from 'rxjs';

import { environment } from '../../../environments/environment';

import { LocateRequest } from '../models/locate-request';

import { LocateResponse } from '../models/locate-response';

@Injectable({
  providedIn: 'root'
})
export class ClaimService {

  private readonly http = inject(HttpClient);

  private readonly baseUrl =
    `${environment.apiUrl}/v1`;

  locate(
    request: LocateRequest
  ): Observable<LocateResponse> {

    return this.http.post<LocateResponse>(
      `${this.baseUrl}/locate`,
      request
    );

  }

}