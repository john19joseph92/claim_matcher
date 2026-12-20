import { Injectable, inject } from '@angular/core';

import { HttpClient, HttpParams } from '@angular/common/http';

import { Observable } from 'rxjs';

import { environment } from '../../../environments/environment';

import { AddressSearchResponse } from '../models/address-search-response';

@Injectable({
  providedIn: 'root'
})
export class AddressService {

  private readonly http = inject(HttpClient);

  private readonly baseUrl =
    `${environment.apiUrl}/v1/address`;

  searchAddresses(
    address: string,
    limit: number = 10
  ): Observable<AddressSearchResponse> {

    const params = new HttpParams()
      .set('address', address)
      .set('limit', limit);

    return this.http.get<AddressSearchResponse>(
      `${this.baseUrl}/search`,
      { params }
    );

  }

}