import { Routes } from '@angular/router';

import { LoginComponent } from './core/auth/login/login.component';
import { RegisterComponent } from './core/auth/register/register.component';
import { DashboardComponent } from './features/admin/dashboard/dashboard.component';
import { ScannerComponent } from './features/operator/scanner/scanner.component';
import { OperatorPaymentsComponent } from './features/operator/payments/operator-payments.component';
import { ClientDashboardComponent } from './features/client/dashboard/dashboard.component';
import { EventDetailsComponent } from './features/client/event-details/event-details.component';
import { MyTicketsComponent } from './features/client/my-tickets/my-tickets.component';
import { CryptoCheckoutComponent } from './features/client/crypto-checkout/crypto-checkout.component';
import { LandingPageComponent } from './features/landing/landing-page.component';
import { authGuard } from './core/guards/auth-guard';
import { CheckoutComponent } from './features/client/checkout/checkout.component';

export const routes: Routes = [
  { path: '', component: LandingPageComponent },
  { path: 'login', component: LoginComponent },
  { path: 'register', component: RegisterComponent },

  {
    path: 'admin',
    component: DashboardComponent,
    canActivate: [authGuard],
    data: { role: 'ADMIN' }
  },

  {
    path: 'scanner',
    component: ScannerComponent,
    canActivate: [authGuard],
    data: { role: 'OPERATOR' }
  },

  {
    path: 'operator/payments',
    component: OperatorPaymentsComponent,
    canActivate: [authGuard],
    data: { role: 'OPERATOR' }
  },

  {
    path: 'dashboard',
    component: ClientDashboardComponent,
    canActivate: [authGuard],
    data: { role: 'USER' }
  },

  {
    path: 'event/:id',
    component: EventDetailsComponent,
    canActivate: [authGuard],
    data: { role: 'USER' }
  },

  {
    path: 'checkout/:reference',
    component: CryptoCheckoutComponent,
    canActivate: [authGuard],
    data: { role: 'USER' }
  },

  {
    path: 'my-tickets',
    component: MyTicketsComponent,
    canActivate: [authGuard],
    data: { role: 'USER' }
    {
    path: 'checkout/:eventId/:zoneId',
    component: CheckoutComponent,
    canActivate: [authGuard],
    data: { role: 'USER' }
  },
  { 
    path: 'my-tickets', 
    component: MyTicketsComponent, 
    canActivate: [authGuard], 
    data: { role: 'USER' } 
  },

  { path: '**', redirectTo: '' }
];