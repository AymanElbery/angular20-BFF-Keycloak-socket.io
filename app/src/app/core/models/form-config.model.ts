export interface FormFieldConfig {
  key: string;
  type: 'text' | 'email' | 'password' | 'number' | 'select' | 'checkbox' | 'radio' | 'textarea';
  label: string;
  placeholder?: string;
  required: boolean;
  validators?: FormValidator[];
  options?: SelectOption[];
  defaultValue?: any;
  disabled?: boolean;
  order: number;
}

export interface FormValidator {
  type: 'required' | 'email' | 'minLength' | 'maxLength' | 'pattern';
  value?: any;
  message: string;
}

export interface SelectOption {
  value: any;
  label: string;
}

export interface FormConfig {
  id: string;
  title: string;
  description?: string;
  fields: FormFieldConfig[];
  submitUrl: string;
  method: 'POST' | 'PUT' | 'PATCH';
}