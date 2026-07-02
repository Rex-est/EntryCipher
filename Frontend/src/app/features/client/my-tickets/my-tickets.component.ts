import { Component, OnInit, inject, signal, ChangeDetectionStrategy } from '@angular/core';
import { CommonModule } from '@angular/common';
import { Router, RouterLink } from '@angular/router';
import { TicketService, TicketResponse, DynamicQRResponse } from '../../../core/services/ticket.service';
import { EventService, EventResponse } from '../../admin/services/event.service';
import { AuthService } from '../../../core/services/auth.service';
import { GlassCardComponent } from '../../../shared/components/glass-card/glass-card.component';
import * as QRCode from 'qrcode';

interface QRState extends DynamicQRResponse {
  qrImage: string;
}

@Component({
  selector: 'app-my-tickets',
  standalone: true,
  imports: [CommonModule, RouterLink, GlassCardComponent],
  templateUrl: './my-tickets.component.html',
  changeDetection: ChangeDetectionStrategy.OnPush
})
export class MyTicketsComponent implements OnInit {
  private ticketService = inject(TicketService);
  private eventService = inject(EventService);
  private authService = inject(AuthService);
  private router = inject(Router);

  tickets = signal<TicketResponse[]>([]);
  events = signal<EventResponse[]>([]);
  qrData = signal<{ [key: string]: QRState }>({});
  showMobileMenu = signal(false);

  ngOnInit() {
    this.ticketService.getMyTickets().subscribe(data => this.tickets.set(data));
    this.eventService.getEvents().subscribe(data => this.events.set(data));
  }

  async copyTicketCode(code: string) {
    try {
      await navigator.clipboard.writeText(code);
      alert('Código copiado al portapapeles');
    } catch (err) {
      console.error('Error copying ticket code', err);
    }
  }

  logout() {
    this.authService.logout();
    this.router.navigate(['/login']);
  }

  getEventName(eventId: number): string {
    return this.events().find(e => e.id === eventId)?.name || 'Evento Desconocido';
  }

  async generateQR(ticketCode: string) {
    this.ticketService.getDynamicQR(ticketCode).subscribe(async res => {
      try {
        const qrImage = await QRCode.toDataURL(`${ticketCode}|${res.dynamic_token}`, {
          width: 300,
          margin: 2,
          color: {
            dark: '#e11d48', // rose-600
            light: '#0f172a' // slate-900
          }
        });

        this.qrData.update(prev => ({ 
          ...prev, 
          [ticketCode]: { ...res, qrImage } 
        }));
        
        const timer = setInterval(() => {
          const currentData = this.qrData()[ticketCode];
          if (currentData && currentData.expires_in > 0) {
            this.qrData.update(prev => ({
              ...prev,
              [ticketCode]: { ...currentData, expires_in: currentData.expires_in - 1 }
            }));
          } else {
            clearInterval(timer);
            this.generateQR(ticketCode);
          }
        }, 1000);
      } catch (err) {
        console.error('Error generating QR code', err);
      }
    });
  }
}
