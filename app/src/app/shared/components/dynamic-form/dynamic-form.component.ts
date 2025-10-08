import { Component, Input, Output, EventEmitter, OnInit, signal, computed, inject } from '@angular/core';
import { CommonModule } from '@angular/common';
import { ReactiveFormsModule, FormBuilder, FormGroup, Validators, AbstractControl } from '@angular/forms';
import { FormConfig, FormFieldConfig, FormValidator } from '../../../core/models/form-config.model';
import { HttpClient } from '@angular/common/http';

@Component({
  selector: 'app-dynamic-form',
  standalone: true,
  imports: [CommonModule, ReactiveFormsModule],
  templateUrl: './dynamic-form.component.html',
  styleUrls: ['./dynamic-form.component.scss']
})
export class DynamicFormComponent implements OnInit {
  @Input() formConfig: FormConfig | null = null;
  @Input() configUrl: string | null = null;
  @Output() formSubmit = new EventEmitter<any>();
  @Output() formReset = new EventEmitter<void>();

  private fb = inject(FormBuilder);
  private http = inject(HttpClient);

  config = signal<FormConfig | null>(null);
  form = signal<FormGroup | null>(null);
  submitting = signal<boolean>(false);

  sortedFields = computed(() => {
    return this.config()?.fields?.sort((a, b) => a.order - b.order) || [];
  });

  ngOnInit(): void {
    if (this.formConfig) {
      this.config.set(this.formConfig);
      this.buildForm();
    } else if (this.configUrl) {
      this.loadConfig();
    }
  }

  private loadConfig(): void {
    if (!this.configUrl) return;

    this.http.get<FormConfig>(this.configUrl).subscribe({
      next: (config) => {
        this.config.set(config);
        this.buildForm();
      },
      error: (error) => {
        console.error('Failed to load form config:', error);
      }
    });
  }

  private buildForm(): void {
    const formConfig = this.config();
    if (!formConfig) return;

    const group: { [key: string]: any } = {};

    formConfig.fields.forEach(field => {
      const validators = this.buildValidators(field);
      group[field.key] = [
        { value: field.defaultValue || '', disabled: field.disabled || false },
        validators
      ];
    });

    this.form.set(this.fb.group(group));
  }

  private buildValidators(field: FormFieldConfig): any[] {
    const validators: any[] = [];

    if (field.required) {
      validators.push(Validators.required);
    }

    if (field.type === 'email') {
      validators.push(Validators.email);
    }

    field.validators?.forEach(validator => {
      switch (validator.type) {
        case 'minLength':
          validators.push(Validators.minLength(validator.value));
          break;
        case 'maxLength':
          validators.push(Validators.maxLength(validator.value));
          break;
        case 'pattern':
          validators.push(Validators.pattern(validator.value));
          break;
      }
    });

    return validators;
  }

  isFieldInvalid(fieldKey: string): boolean {
    const field = this.form()?.get(fieldKey);
    return !!(field && field.invalid && (field.dirty || field.touched));
  }

  getFieldErrors(fieldKey: string): string[] {
    const field = this.form()?.get(fieldKey);
    const fieldConfig = this.config()?.fields.find(f => f.key === fieldKey);
    const errors: string[] = [];

    if (field?.errors) {
      Object.keys(field.errors).forEach(errorKey => {
        const customValidator = fieldConfig?.validators?.find(v => v.type === errorKey);
        if (customValidator) {
          errors.push(customValidator.message);
        } else {
          // Default error messages
          switch (errorKey) {
            case 'required':
              errors.push(`${fieldConfig?.label} is required`);
              break;
            case 'email':
              errors.push('Please enter a valid email address');
              break;
            case 'minlength':
              errors.push(`Minimum length is ${field.errors?.[errorKey]?.requiredLength ?? ''}`);
              break;
            case 'maxlength':
              errors.push(`Maximum length is ${field.errors?.[errorKey]?.requiredLength ?? ''}`);
              break;
            default:
              errors.push(`Invalid ${fieldConfig?.label}`);
          }
        }
      });
    }

    return errors;
  }

  onSubmit(): void {
    const form = this.form();
    if (!form || form.invalid) return;

    this.submitting.set(true);
    this.formSubmit.emit(form.value);

    // Reset submitting state after a delay (you might want to handle this in parent component)
    setTimeout(() => {
      this.submitting.set(false);
    }, 1000);
  }

  onReset(): void {
    this.form()?.reset();
    this.formReset.emit();
  }
}