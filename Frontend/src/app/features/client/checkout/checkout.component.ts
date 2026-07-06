import { Component, OnInit, ChangeDetectionStrategy, inject, signal } from '@angular/core';
import { CommonModule } from '@angular/common';
import { FormsModule } from '@angular/forms';
import { ActivatedRoute, Router, RouterLink } from '@angular/router';
import { EventService, EventResponse, EventZone } from '../../admin/services/event.service';
import { TicketService } from '../../../core/services/ticket.service';
import { CHECKOUT_DEMO_CARD, CHECKOUT_SECURITY_MESSAGE } from './checkout.constants';

@Component({
  selector: 'app-checkout',
  standalone: true,
  imports: [CommonModule, FormsModule, RouterLink],
  templateUrl: './checkout.component.html',
  changeDetection: ChangeDetectionStrategy.OnPush
})
export class CheckoutComponent implements OnInit {
  private route = inject(ActivatedRoute);
  private router = inject(Router);
  private eventService = inject(EventService);
  private ticketService = inject(TicketService);

  event = signal<EventResponse | null>(null);
  zone = signal<EventZone | null>(null);
  price = signal(0);

  cardName = '';
  cardNumber = '';
  expiryDate = '';
  cvv = '';

  loading = signal(false);
  errorMessage = signal('');
  successMessage = signal('');
  demoCard = CHECKOUT_DEMO_CARD;
  securityMessage = CHECKOUT_SECURITY_MESSAGE;

  ngOnInit() {
    const eventId = Number(this.route.snapshot.paramMap.get('eventId'));
    const zoneId = Number(this.route.snapshot.paramMap.get('zoneId'));

    if (!eventId || !zoneId) {
      this.errorMessage.set('No se recibieron los datos necesarios para iniciar la compra.');
      return;
    }

    this.eventService.getEvents().subscribe({
      next: (events) => {
        const selectedEvent = events.find((ev) => ev.id === eventId) || null;
        const selectedZone = selectedEvent?.zones?.find((z) => z.id === zoneId) || null;

        this.event.set(selectedEvent);
        this.zone.set(selectedZone);

        if (!selectedEvent || !selectedZone) {
          this.errorMessage.set('No se pudo encontrar el evento o la zona seleccionada.');
          return;
        }

        this.price.set(this.getActivePrice(selectedZone));
      },
      error: () => {
        this.errorMessage.set('No se pudo cargar la información del evento.');
      }
    });
  }

  getActivePrice(zone: EventZone): number {
    if (!zone.tiers || zone.tiers.length === 0) return 0;
    return Math.min(...zone.tiers.map((tier) => tier.price));
  }

  formatCardNumber() {
    const digitsOnly = this.cardNumber.replace(/\D/g, '').slice(0, 16);
    this.cardNumber = digitsOnly.replace(/(.{4})/g, '$1 ').trim();
  }

  formatExpiryDate() {
    const digitsOnly = this.expiryDate.replace(/\D/g, '').slice(0, 4);

    if (digitsOnly.length >= 3) {
      this.expiryDate = `${digitsOnly.slice(0, 2)}/${digitsOnly.slice(2)}`;
      return;
    }

    this.expiryDate = digitsOnly;
  }

  formatCvv() {
    this.cvv = this.cvv.replace(/\D/g, '').slice(0, 3);
  }

  private isPaymentFormValid(): boolean {
    const cardDigits = this.cardNumber.replace(/\s/g, '');
    const expiryPattern = /^(0[1-9]|1[0-2])\/\d{2}$/;

    if (this.cardName.trim().length < 3) {
      this.errorMessage.set('Ingresa el nombre del titular de la tarjeta.');
      return false;
    }

    if (cardDigits.length !== 16) {
      this.errorMessage.set('El número de tarjeta debe tener 16 dígitos.');
      return false;
    }

    if (!expiryPattern.test(this.expiryDate)) {
      this.errorMessage.set('Ingresa una fecha de expiración válida en formato MM/AA.');
      return false;
    }

    if (this.cvv.length !== 3) {
      this.errorMessage.set('El CVV debe tener 3 dígitos.');
      return false;
    }

    return true;
  }

  confirmPayment() {
    const selectedEvent = this.event();
    const selectedZone = this.zone();

    this.errorMessage.set('');
    this.successMessage.set('');

    if (!selectedEvent || !selectedZone?.id) {
      this.errorMessage.set('No se pudo procesar la compra porque faltan datos del evento.');
      return;
    }

    if (!this.isPaymentFormValid()) return;

    this.loading.set(true);

    setTimeout(() => {
      this.ticketService.buyTicket({
        event_id: selectedEvent.id,
        zone_id: selectedZone.id as number
      }).subscribe({
        next: () => {
          this.loading.set(false);
          this.successMessage.set('Pago simulado aprobado. Entrada generada correctamente.');
          setTimeout(() => this.router.navigate(['/my-tickets']), 1800);
        },
        error: (err) => {
          this.loading.set(false);
          this.errorMessage.set(err.error?.detail || 'No se pudo completar la compra.');
        }
      });
    }, 1200);
  }
}

