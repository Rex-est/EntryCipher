import { Component, OnInit, OnDestroy, inject } from '@angular/core';
import { FormsModule } from '@angular/forms';
import { CommonModule } from '@angular/common';
import { GlassCardComponent } from '../../../shared/components/glass-card/glass-card.component';
import { TicketService, ValidationResponse } from '../../../core/services/ticket.service';
import { Html5QrcodeScanner } from 'html5-qrcode';

@Component({
  selector: 'app-scanner',
  standalone: true,
  imports: [CommonModule, FormsModule, GlassCardComponent],
  templateUrl: './scanner.component.html'
})
export class ScannerComponent implements OnInit, OnDestroy {
  private ticketService = inject(TicketService);
  
  ticketCode: string = '';
  validationResult: ValidationResponse | null = null;
  errorMessage: string | null = null;
  isScanning: boolean = false;
  isValidating: boolean = false; // Bloqueo para evitar múltiples peticiones
  
  private html5QrScanner: Html5QrcodeScanner | null = null;

  ngOnInit() {
    this.initScanner();
  }

  initScanner() {
    this.html5QrScanner = new Html5QrcodeScanner(
      "reader", 
      { fps: 10, qrbox: { width: 250, height: 250 } },
      /* verbose= */ false
    );
    
    this.html5QrScanner.render(this.onScanSuccess.bind(this), this.onScanFailure.bind(this));
  }

  onScanSuccess(decodedText: string, decodedResult: any) {
    if (this.isValidating || this.validationResult) return; // Ignorar si ya está validando o si ya hubo éxito
    
    console.log(`Code scanned: ${decodedText}`);
    this.ticketCode = decodedText;
    this.validarTicket();
  }

  onScanFailure(error: any) {
    // We ignore scan failures to avoid flooding the console
  }

  validarTicket() {
    if (!this.ticketCode || this.isValidating) return;

    this.isValidating = true;
    this.errorMessage = null;
    this.validationResult = null;

    this.ticketService.validateTicket(this.ticketCode).subscribe({
      next: (res) => {
        this.validationResult = res;
        this.isValidating = false;
      },
      error: (err) => {
        this.errorMessage = err.error?.detail || 'Error al validar el ticket';
        this.isValidating = false;
      }
    });
  }

  clear() {
    this.ticketCode = '';
    this.validationResult = null;
    this.errorMessage = null;
    this.isValidating = false;
  }

  ngOnDestroy() {
    if (this.html5QrScanner) {
      this.html5QrScanner.clear().catch(error => console.error('Failed to clear scanner', error));
    }
  }
}
