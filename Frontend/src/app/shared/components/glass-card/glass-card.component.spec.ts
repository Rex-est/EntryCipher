import { TestBed } from '@angular/core/testing';
import { GlassCardComponent } from './glass-card.component';
import { Component } from '@angular/core';
import { By } from '@angular/platform-browser';
import { describe, it, expect, beforeEach, vi } from 'vitest';

@Component({
  standalone: true,
  imports: [GlassCardComponent],
  template: `<app-glass-card>Content</app-glass-card>`
})
class TestHostComponent {}

describe('GlassCardComponent', () => {
  beforeEach(async () => {
    await TestBed.configureTestingModule({
      imports: [GlassCardComponent, TestHostComponent]
    }).compileComponents();
  });

  it('debe crearse', () => {
    const fixture = TestBed.createComponent(GlassCardComponent);
    const component = fixture.componentInstance;
    expect(component).toBeTruthy();
  });

  it('debe renderizar el contenido proyectado', () => {
    const fixture = TestBed.createComponent(TestHostComponent);
    fixture.detectChanges();
    const compiled = fixture.nativeElement as HTMLElement;
    expect(compiled.textContent).toContain('Content');
  });

  it('debe aplicar la clase personalizada', () => {
    const fixture = TestBed.createComponent(GlassCardComponent);
    const component = fixture.componentInstance;
    component.customClass = 'my-custom-class';
    fixture.detectChanges();
    const div = fixture.debugElement.query(By.css('.glass-box'));
    expect(div.nativeElement.classList.contains('my-custom-class')).toBe(true);
  });

  it('debe actualizar estilos en mousedown', () => {
    const fixture = TestBed.createComponent(GlassCardComponent);
    const component = fixture.componentInstance;
    const updateStylesSpy = vi.spyOn(component as any, 'updateStyles');
    component.onMouseDown();
    expect(component['isClicked']).toBe(true);
    expect(updateStylesSpy).toHaveBeenCalled();
  });

  it('debe configurar ResizeObserver si está disponible', () => {
    const fixture = TestBed.createComponent(GlassCardComponent);
    const component = fixture.componentInstance;
    
    // Crear el elemento mock
    component.glassBox = { nativeElement: document.createElement('div') } as any;

    // Usar función normal en lugar de vi.fn() para el constructor
    (window as any).ResizeObserver = function() {
      this.observe = vi.fn();
      this.unobserve = vi.fn();
      this.disconnect = vi.fn();
    };
    const observerSpy = vi.spyOn(window, 'ResizeObserver' as any);
    
    component.ngAfterViewInit();
    
    expect(observerSpy).toHaveBeenCalled();
  });

  it('debe actualizar estilos al cambiar inputs', () => {
    const fixture = TestBed.createComponent(GlassCardComponent);
    const component = fixture.componentInstance;
    
    // Simular que la vista está inicializada para que updateStyles funcione
    component.glassBox = { nativeElement: document.createElement('div') } as any;
    
    const updateStylesSpy = vi.spyOn(component as any, 'updateStyles');
    component.ngOnChanges({
      radius: { currentValue: 20, previousValue: 40, firstChange: false, isFirstChange: () => false }
    } as any);
    
    expect(updateStylesSpy).toHaveBeenCalled();
  });

  it('debe tener radio predeterminado', () => {
    const fixture = TestBed.createComponent(GlassCardComponent);
    const component = fixture.componentInstance;
    expect(component.radius).toBe(40);
  });
});
