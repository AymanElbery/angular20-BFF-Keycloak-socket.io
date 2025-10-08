import { Directive, ElementRef, Input, OnInit, inject } from '@angular/core';

@Directive({
  selector: '[appRtl]',
  standalone: true
})
export class RtlDirective implements OnInit {
  @Input() appRtl: boolean = false;

  private el = inject(ElementRef);

  ngOnInit(): void {
    this.updateDirection();
  }

  @Input() set rtlEnabled(enabled: boolean) {
    this.appRtl = enabled;
    this.updateDirection();
  }

  private updateDirection(): void {
    const element = this.el.nativeElement;
    
    if (this.appRtl) {
      element.setAttribute('dir', 'rtl');
      element.classList.add('rtl');
      document.documentElement.setAttribute('dir', 'rtl');
      document.body.classList.add('rtl');
    } else {
      element.setAttribute('dir', 'ltr');
      element.classList.remove('rtl');
      document.documentElement.setAttribute('dir', 'ltr');
      document.body.classList.remove('rtl');
    }
  }
}