import { Component, OnInit, OnDestroy, inject } from '@angular/core';
import { FormsModule } from '@angular/forms';
import { CommonModule } from '@angular/common';
import { GlassCardComponent } from '../../../shared/components/glass-card/glass-card.component';
import {
  TicketService,
  TicketValidationRequest,
  ValidationResponse
} from '../../../core/services/ticket.service';
import { Html5QrcodeScanner } from 'html5-qrcode';

@Component({
  selector: 'app-scanner',
  standalone: true,
  imports: [CommonModule, FormsModule, GlassCardComponent],
  templateUrl: './scanner.component.html'
})
export class ScannerComponent implements OnInit, OnDestroy {
  private ticketService = inject(TicketService);

  qrPayload = '';
  validationResult: ValidationResponse | null = null;
  errorMessage: string | null = null;
  isValidating = false;

  private lastScannedPayload: string | null = null;
  private html5QrScanner: Html5QrcodeScanner | null = null;

  ngOnInit() {
    this.initScanner();
  }

  initScanner() {
    this.html5QrScanner = new Html5QrcodeScanner(
      'reader',
      { fps: 10, qrbox: { width: 250, height: 250 } },
      false
    );

    this.html5QrScanner.render(
      this.onScanSuccess.bind(this),
      this.onScanFailure.bind(this)
    );
  }

  onScanSuccess(decodedText: string) {
    if (
      this.isValidating ||
      this.validationResult ||
      decodedText === this.lastScannedPayload
    ) {
      return;
    }

    this.lastScannedPayload = decodedText;
    this.qrPayload = decodedText;
    this.validarTicket();
  }

  onScanFailure() {
    // El lector puede fallar mientras busca un QR; no se muestra como error.
  }

  private parseQrPayload(): TicketValidationRequest {
    const separatorIndex = this.qrPayload.lastIndexOf('|');

    if (
      separatorIndex <= 0 ||
      separatorIndex === this.qrPayload.length - 1
    ) {
      throw new Error('Escanea un QR dinámico válido.');
    }

    const ticket_code = this.qrPayload
      .slice(0, separatorIndex)
      .trim();

    const dynamic_token = this.qrPayload
      .slice(separatorIndex + 1)
      .trim();

    if (!/^\d{6}$/.test(dynamic_token)) {
      throw new Error('El QR no contiene un token dinámico válido.');
    }

    return {
      ticket_code,
      dynamic_token
    };
  }

  validarTicket() {
    if (!this.qrPayload || this.isValidating) {
      return;
    }

    let requestData: TicketValidationRequest;

    try {
      requestData = this.parseQrPayload();
    } catch (error) {
      this.errorMessage = error instanceof Error
        ? error.message
        : 'QR inválido.';
      return;
    }

    this.isValidating = true;
    this.errorMessage = null;
    this.validationResult = null;

    this.ticketService.validateTicket(requestData).subscribe({
      next: (response) => {
        this.validationResult = response;
        this.isValidating = false;
      },
      error: (error) => {
        this.errorMessage = error.error?.detail
          || 'Error al validar el ticket.';
        this.isValidating = false;
      }
    });
  }

  clear() {
    this.qrPayload = '';
    this.validationResult = null;
    this.errorMessage = null;
    this.isValidating = false;
    this.lastScannedPayload = null;
  }

  ngOnDestroy() {
    if (this.html5QrScanner) {
      this.html5QrScanner.clear().catch(
        error => console.error('Failed to clear scanner', error)
      );
    }
  }
}