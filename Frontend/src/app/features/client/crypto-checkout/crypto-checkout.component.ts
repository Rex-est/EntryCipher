import {
  ChangeDetectionStrategy,
  Component,
  OnDestroy,
  OnInit,
  inject,
  signal
} from '@angular/core';
import { CommonModule } from '@angular/common';
import { ActivatedRoute, Router, RouterLink } from '@angular/router';

import * as QRCode from 'qrcode';

import {
  PaymentIntentResponse,
  PaymentService,
  PaymentStatus
} from '../../../core/services/payment.service';
import {
  EventResponse,
  EventService
} from '../../admin/services/event.service';

@Component({
  selector: 'app-crypto-checkout',
  standalone: true,
  imports: [CommonModule, RouterLink],
  templateUrl: './crypto-checkout.component.html',
  changeDetection: ChangeDetectionStrategy.OnPush
})
export class CryptoCheckoutComponent implements OnInit, OnDestroy {
  private route = inject(ActivatedRoute);
  private router = inject(Router);
  private paymentService = inject(PaymentService);
  private eventService = inject(EventService);

  payment = signal<PaymentIntentResponse | null>(null);
  event = signal<EventResponse | null>(null);

  qrImage = signal('');
  error = signal('');
  isLoading = signal(true);
  copied = signal(false);
  remainingSeconds = signal(0);

  private reference = '';
  private countdownTimer?: number;
  private pollingTimer?: number;

  ngOnInit() {
    const reference = this.route.snapshot.paramMap.get('reference');

    if (!reference) {
      this.error.set('No se encontró una referencia de pago válida.');
      this.isLoading.set(false);
      return;
    }

    this.reference = reference;
    this.loadPayment(true);

    this.countdownTimer = window.setInterval(() => {
      this.refreshCountdown();
    }, 1000);

    this.pollingTimer = window.setInterval(() => {
      const currentPayment = this.payment();

      if (
        currentPayment &&
        !this.isTerminalStatus(currentPayment.status)
      ) {
        this.loadPayment(false);
      }
    }, 5000);
  }

  ngOnDestroy() {
    this.stopTimers();
  }

  retry() {
    this.error.set('');
    this.loadPayment(true);
  }

  goBackToEvents() {
    this.router.navigate(['/dashboard']);
  }

  async copyPaymentAddress() {
    const currentPayment = this.payment();

    if (!currentPayment) {
      return;
    }

    try {
      await navigator.clipboard.writeText(
        currentPayment.payment_address
      );

      this.copied.set(true);

      window.setTimeout(() => {
        this.copied.set(false);
      }, 1800);
    } catch {
      this.error.set(
        'No se pudo copiar la dirección. Intenta copiarla manualmente.'
      );
    }
  }

  getZoneName(): string {
    const currentEvent = this.event();
    const currentPayment = this.payment();

    if (!currentEvent || !currentPayment) {
      return 'Zona seleccionada';
    }

    return (currentEvent.zones ?? []).find(
      zone => zone.id === currentPayment.zone_id
    )?.name || 'Zona seleccionada';
  }

  getStatusLabel(status: PaymentStatus): string {
    const labels: Record<PaymentStatus, string> = {
      PENDING: 'Esperando pago',
      PAYMENT_DETECTED: 'Pago detectado',
      CONFIRMING: 'Confirmando red',
      CONFIRMED: 'Pago confirmado',
      TICKET_ISSUED: 'Entrada emitida',
      EXPIRED: 'Pago expirado',
      CANCELLED: 'Pago cancelado',
      REJECTED: 'Pago rechazado'
    };

    return labels[status];
  }

  formatCountdown(seconds: number): string {
    const safeSeconds = Math.max(seconds, 0);
    const minutes = Math.floor(safeSeconds / 60);
    const remaining = safeSeconds % 60;

    return `${minutes.toString().padStart(2, '0')}:${remaining
      .toString()
      .padStart(2, '0')}`;
  }

  private loadPayment(showLoader: boolean) {
    if (showLoader) {
      this.isLoading.set(true);
    }

    this.paymentService.getIntent(this.reference).subscribe({
      next: async payment => {
        this.payment.set(payment);
        this.refreshCountdown();

        if (!this.event()) {
          this.loadEvent(payment.event_id);
        }

        await this.generatePaymentQr(payment.payment_address);

        this.isLoading.set(false);

        if (this.isTerminalStatus(payment.status)) {
          this.stopPollingOnly();
        }
      },
      error: err => {
        this.error.set(
          err.error?.detail ||
          'No se pudo obtener el estado de la orden de pago.'
        );
        this.isLoading.set(false);
      }
    });
  }

  private loadEvent(eventId: number) {
    this.eventService.getEvents().subscribe({
      next: events => {
        this.event.set(
          events.find(event => event.id === eventId) || null
        );
      }
    });
  }

  private async generatePaymentQr(paymentAddress: string) {
    try {
      const qr = await QRCode.toDataURL(paymentAddress, {
        width: 320,
        margin: 1,
        errorCorrectionLevel: 'M',
        color: {
          dark: '#020617',
          light: '#f8fafc'
        }
      });

      this.qrImage.set(qr);
    } catch {
      this.error.set('No se pudo generar el código QR del pago.');
    }
  }

  private refreshCountdown() {
    const currentPayment = this.payment();

    if (!currentPayment) {
      return;
    }

    const expiresAt = new Date(
      currentPayment.expires_at
    ).getTime();

    const seconds = Math.max(
      0,
      Math.ceil((expiresAt - Date.now()) / 1000)
    );

    this.remainingSeconds.set(seconds);

    if (
      seconds === 0 &&
      !this.isTerminalStatus(currentPayment.status)
    ) {
      this.loadPayment(false);
    }
  }

  private isTerminalStatus(status: PaymentStatus): boolean {
    return [
      'TICKET_ISSUED',
      'EXPIRED',
      'CANCELLED',
      'REJECTED'
    ].includes(status);
  }

  private stopPollingOnly() {
    if (this.pollingTimer) {
      window.clearInterval(this.pollingTimer);
      this.pollingTimer = undefined;
    }
  }

  private stopTimers() {
    this.stopPollingOnly();

    if (this.countdownTimer) {
      window.clearInterval(this.countdownTimer);
      this.countdownTimer = undefined;
    }
  }
}