import { Injectable, inject } from '@angular/core';
import { HttpClient, HttpParams } from '@angular/common/http';
import { Observable } from 'rxjs';

import { environment } from '../../../environments/environment';

export type PaymentStatus =
  | 'PENDING'
  | 'PAYMENT_DETECTED'
  | 'CONFIRMING'
  | 'CONFIRMED'
  | 'TICKET_ISSUED'
  | 'EXPIRED'
  | 'CANCELLED'
  | 'REJECTED';

export interface PaymentIntentCreate {
  event_id: number;
  zone_id: number;
}

export interface PaymentIntentResponse {
  reference: string;
  event_id: number;
  zone_id: number;
  pricing_tier_id: number;

  amount_pen: number;
  amount_usdt: number;
  exchange_rate: number;

  currency: string;
  network: string;
  payment_address: string;
  is_demo: boolean;

  status: PaymentStatus;
  confirmations: number;
  confirmations_required: number;

  transaction_hash: string | null;
  ticket_id: number | null;

  expires_at: string;
  detected_at: string | null;
  confirmed_at: string | null;
  created_at: string;
}

@Injectable({
  providedIn: 'root'
})
export class PaymentService {
  private http = inject(HttpClient);
  private apiUrl = `${environment.apiUrl}/payments`;

  createIntent(
    data: PaymentIntentCreate
  ): Observable<PaymentIntentResponse> {
    return this.http.post<PaymentIntentResponse>(
      `${this.apiUrl}/intents`,
      data
    );
  }

  getIntent(reference: string): Observable<PaymentIntentResponse> {
    return this.http.get<PaymentIntentResponse>(
      `${this.apiUrl}/intents/${reference}`
    );
  }

  getOperatorIntents(
    paymentStatus?: PaymentStatus
  ): Observable<PaymentIntentResponse[]> {
    let params = new HttpParams();

    if (paymentStatus) {
      params = params.set('status', paymentStatus);
    }

    return this.http.get<PaymentIntentResponse[]>(
      `${this.apiUrl}/operator/intents`,
      { params }
    );
  }

  detectPayment(reference: string): Observable<PaymentIntentResponse> {
    return this.http.post<PaymentIntentResponse>(
      `${this.apiUrl}/operator/intents/${reference}/detect`,
      {}
    );
  }

  advanceConfirmation(
    reference: string
  ): Observable<PaymentIntentResponse> {
    return this.http.post<PaymentIntentResponse>(
      `${this.apiUrl}/operator/intents/${reference}/confirmations`,
      {}
    );
  }
}