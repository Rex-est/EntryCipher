import {
  ChangeDetectionStrategy,
  Component,
  OnInit,
  inject,
  signal
} from '@angular/core';
import { CommonModule } from '@angular/common';
import { Router } from '@angular/router';

import {
  PaymentIntentResponse,
  PaymentService,
  PaymentStatus
} from '../../../core/services/payment.service';
import { AuthService } from '../../../core/services/auth.service';

@Component({
  selector: 'app-operator-payments',
  standalone: true,
  imports: [CommonModule],
  templateUrl: './operator-payments.component.html',
  changeDetection: ChangeDetectionStrategy.OnPush
})
export class OperatorPaymentsComponent implements OnInit {
  private paymentService = inject(PaymentService);
  private authService = inject(AuthService);
  private router = inject(Router);

  payments = signal<PaymentIntentResponse[]>([]);
  selectedPayment = signal<PaymentIntentResponse | null>(null);

  isLoading = signal(true);
  isActionLoading = signal(false);
  error = signal('');
  success = signal('');
  activeFilter = signal<PaymentStatus | 'ALL'>('ALL');

  ngOnInit() {
    this.loadPayments();
  }

  loadPayments() {
    this.isLoading.set(true);
    this.error.set('');

    const filter = this.activeFilter();

    this.paymentService.getOperatorIntents(
      filter === 'ALL' ? undefined : filter
    ).subscribe({
      next: payments => {
        this.payments.set(payments);

        const currentSelected = this.selectedPayment();

        if (currentSelected) {
          const updated = payments.find(
            payment => payment.reference === currentSelected.reference
          );

          this.selectedPayment.set(updated || null);
        } else if (payments.length > 0) {
          this.selectedPayment.set(payments[0]);
        }

        this.isLoading.set(false);
      },
      error: err => {
        this.error.set(
          err.error?.detail ||
          'No se pudieron cargar las órdenes de pago.'
        );
        this.isLoading.set(false);
      }
    });
  }

  setFilter(filter: PaymentStatus | 'ALL') {
    this.activeFilter.set(filter);
    this.selectedPayment.set(null);
    this.loadPayments();
  }

  selectPayment(payment: PaymentIntentResponse) {
    this.selectedPayment.set(payment);
    this.success.set('');
    this.error.set('');
  }

  detectPayment() {
    const payment = this.selectedPayment();

    if (!payment) {
      return;
    }

    this.isActionLoading.set(true);
    this.error.set('');
    this.success.set('');

    this.paymentService.detectPayment(payment.reference).subscribe({
      next: updated => {
        this.updateSelectedPayment(updated);
        this.success.set('Pago Sandbox detectado correctamente.');
        this.isActionLoading.set(false);
      },
      error: err => {
        this.error.set(
          err.error?.detail ||
          'No se pudo registrar la detección del pago.'
        );
        this.isActionLoading.set(false);
      }
    });
  }

  advanceConfirmation() {
    const payment = this.selectedPayment();

    if (!payment) {
      return;
    }

    this.isActionLoading.set(true);
    this.error.set('');
    this.success.set('');

    this.paymentService.advanceConfirmation(
      payment.reference
    ).subscribe({
      next: updated => {
        this.updateSelectedPayment(updated);

        if (updated.status === 'TICKET_ISSUED') {
          this.success.set(
            'Pago confirmado. La entrada fue emitida correctamente.'
          );
        } else {
          this.success.set(
            `Confirmación ${updated.confirmations}/${updated.confirmations_required} registrada.`
          );
        }

        this.isActionLoading.set(false);
      },
      error: err => {
        this.error.set(
          err.error?.detail ||
          'No se pudo registrar la confirmación.'
        );
        this.isActionLoading.set(false);
      }
    });
  }

  getStatusLabel(status: PaymentStatus): string {
    const labels: Record<PaymentStatus, string> = {
      PENDING: 'Pendiente',
      PAYMENT_DETECTED: 'Pago detectado',
      CONFIRMING: 'Confirmando',
      CONFIRMED: 'Confirmado',
      TICKET_ISSUED: 'Entrada emitida',
      EXPIRED: 'Expirado',
      CANCELLED: 'Cancelado',
      REJECTED: 'Rechazado'
    };

    return labels[status];
  }

  canDetect(payment: PaymentIntentResponse): boolean {
    return payment.status === 'PENDING';
  }

  canConfirm(payment: PaymentIntentResponse): boolean {
    return [
      'PAYMENT_DETECTED',
      'CONFIRMING',
      'CONFIRMED'
    ].includes(payment.status);
  }

  logout() {
    this.authService.logout();
    this.router.navigate(['/login']);
  }

  private updateSelectedPayment(updated: PaymentIntentResponse) {
    this.selectedPayment.set(updated);

    this.payments.update(payments =>
      payments.map(payment =>
        payment.reference === updated.reference
          ? updated
          : payment
      )
    );
  }
}