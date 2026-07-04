import { Injectable, inject } from '@angular/core';
import { HttpClient } from '@angular/common/http';
import { Observable } from 'rxjs';
import { map } from 'rxjs/operators';

export interface TicketmasterEvent {
  name: string;
  images: { url: string }[];
  dates: { start: { localDate: string } };
  classifications: { genre: { name: string } }[];
  url: string;
}

@Injectable({
  providedIn: 'root'
})
export class TicketmasterService {
  private http = inject(HttpClient);
  private apiKey = 'YOUR_TICKETMASTER_API_KEY'; // User can replace this
  private baseUrl = 'https://app.ticketmaster.com/discovery/v2';

  getFeaturedEvents(): Observable<TicketmasterEvent[]> {
    return this.http.get<any>(`${this.baseUrl}/events.json?apikey=${this.apiKey}&size=12&sort=date,asc`).pipe(
      map(res => res._embedded?.events || [])
    );
  }

  getEventsByCategory(category: string): Observable<TicketmasterEvent[]> {
    return this.http.get<any>(`${this.baseUrl}/events.json?apikey=${this.apiKey}&classification.genre=${category}&size=20`).pipe(
      map(res => res._embedded?.events || [])
    );
  }
}
