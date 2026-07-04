import { Component, OnInit, inject, signal } from '@angular/core';
import { CommonModule } from '@angular/common';
import { RouterLink } from '@angular/router';
import { TicketmasterService, TicketmasterEvent } from '../../core/services/ticketmaster.service';
import { GlassCardComponent } from '../../shared/components/glass-card/glass-card.component';

@Component({
  selector: 'app-landing-page',
  standalone: true,
  imports: [CommonModule, RouterLink, GlassCardComponent],
  templateUrl: './landing-page.component.html',
  styleUrls: ['./landing-page.component.css']
})
export class LandingPageComponent implements OnInit {
  private tmService = inject(TicketmasterService);
  
  featuredEvents = signal<TicketmasterEvent[]>([]);
  categories = [
    { name: 'Conciertos', slug: 'Music', img: 'https://imgmedia.larepublica.pe/1000x590/larepublica/original/2025/05/21/682e5b9e0c0b1eb4b70f90cd.webp' },
    { name: 'Deportes', slug: 'Sports', img: 'https://f.rpp-noticias.io/2025/10/03/022302_1798250.jpg?width=1020&quality=80' },
    { name: 'Teatros', slug: 'Arts', img: 'https://larepublica.cronosmedia.glr.pe/original/2026/01/30/697d80b543ba9353c30cc927.jpg' },
    { name: 'Entretenimiento', slug: 'Entertainment', img: 'https://imgmedia.larepublica.pe/1000x590/larepublica/original/2025/12/16/6941a060d6fe63874202354f.webp' },
    { name: 'Culturales', slug: 'Culture', img: 'https://www.tvperu.gob.pe/sites/default/files/styles/note/public/promperu_7.jpg?itok=QZ4Eo00M' },
    { name: 'Circos', slug: 'Family', img: 'https://cuentaartes.org/wp-content/uploads/2026/06/circo-de-rusia-en-jockey.jpg' },
  ];

  ngOnInit() {
    this.tmService.getFeaturedEvents().subscribe((events: TicketmasterEvent[]) => {
      this.featuredEvents.set(events);
    });
  }
}
