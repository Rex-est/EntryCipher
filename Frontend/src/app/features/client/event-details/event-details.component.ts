import {
  ChangeDetectionStrategy,
  Component,
  OnInit,
  inject,
  signal
} from '@angular/core';
import { CommonModule } from '@angular/common';
import {
  ActivatedRoute,
  Router,
  RouterLink
} from '@angular/router';
import { FormsModule } from '@angular/forms';

import {
  EventResponse,
  EventService
} from '../../admin/services/event.service';
import { PaymentService } from '../../../core/services/payment.service';
import { EventService, EventResponse } from '../../admin/services/event.service';
import { AuthService } from '../../../core/services/auth.service';
import { GlassCardComponent } from '../../../shared/components/glass-card/glass-card.component';

@Component({
  selector: 'app-event-details',
  standalone: true,
  imports: [
    CommonModule,
    FormsModule,
    RouterLink,
    GlassCardComponent
  ],
  templateUrl: './event-details.component.html',
  changeDetection: ChangeDetectionStrategy.OnPush
})
export class EventDetailsComponent implements OnInit {
  private route = inject(ActivatedRoute);
  private router = inject(Router);
  private eventService = inject(EventService);
  private paymentService = inject(PaymentService);
  private authService = inject(AuthService);

  event = signal<EventResponse | null>(null);
  selectedZone = signal<any>(null);

  checkoutError = signal('');
  isCreatingPayment = signal(false);
  showMobileMenu = signal(false);

  ngOnInit() {
    const id = this.route.snapshot.paramMap.get('id');

    if (id) {
      this.eventService.getEvents().subscribe(events => {
        this.event.set(
          events.find(event => event.id === +id) || null
        );
      });
    }
  }

  logout() {
    this.authService.logout();
    this.router.navigate(['/login']);
  }

  getActivePrice(zone: any): number {
    if (!zone.tiers || zone.tiers.length === 0) {
      return 0;
    }

    return Math.min(
      ...zone.tiers.map((tier: any) => tier.price)
    );
  }

  startCheckout() {
    const currentEvent = this.event();
    const currentZone = this.selectedZone();

    if (!currentEvent || !currentZone) {
      return;
    }

    this.checkoutError.set('');
    this.isCreatingPayment.set(true);

    this.paymentService.createIntent({
      event_id: currentEvent.id,
      zone_id: currentZone.id
    }).subscribe({
      next: payment => {
        this.router.navigate([
          '/checkout',
          payment.reference
        ]);
      },
      error: err => {
        this.checkoutError.set(
          err.error?.detail ||
          'No se pudo crear la orden de pago.'
        );

        this.isCreatingPayment.set(false);
      }
    });
 buyTicket() {
  const currentEvent = this.event();
  const currentZone = this.selectedZone();

  this.purchaseError.set('');

  if (!currentEvent || !currentZone?.id) {
    this.purchaseError.set('Selecciona una zona antes de continuar con la compra.');
    return;
  }

  this.router.navigate(['/checkout', currentEvent.id, currentZone.id]);
}
}