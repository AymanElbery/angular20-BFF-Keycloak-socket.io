import { Injectable, inject, signal } from '@angular/core';
import { HttpClient, HttpParams, HttpHeaders } from '@angular/common/http';
import { Observable, catchError, throwError } from 'rxjs';
import { environment } from '../../../environments/environment';

export interface ApiResponse<T> {
  data: T;
  message?: string;
  status: number;
}

export interface PaginatedResponse<T> {
  data: T[];
  total: number;
  page: number;
  limit: number;
}

@Injectable({
  providedIn: 'root'
})
export abstract class BaseService<T, K = string> {
  protected http = inject(HttpClient);
  protected loading = signal<boolean>(false);
  protected error = signal<string | null>(null);

  constructor(protected endpoint: string) {}

  // Getters for signals
  get isLoading() { return this.loading.asReadonly(); }
  get currentError() { return this.error.asReadonly(); }

  protected getUrl(path: string = ''): string {
    return `${environment.apiUrl}/${this.endpoint}${path}`;
  }

  protected handleError = (error: any): Observable<never> => {
    this.loading.set(false);
    
    let errorMessage = 'An unexpected error occurred';
    
    if (error.status === 400) {
      errorMessage = error.error?.message || 'Bad request';
    } else if (error.status === 401) {
      errorMessage = 'Unauthorized access';
    } else if (error.status === 403) {
      errorMessage = 'Forbidden access';
    } else if (error.status === 404) {
      errorMessage = 'Resource not found';
    } else if (error.status === 500) {
      errorMessage = 'Internal server error';
    }
    
    this.error.set(errorMessage);
    return throwError(() => error);
  };

  // CRUD Operations
  getAll(params?: any): Observable<T[]> {
    this.loading.set(true);
    this.error.set(null);
    
    let httpParams = new HttpParams();
    if (params) {
      Object.keys(params).forEach(key => {
        if (params[key] !== null && params[key] !== undefined) {
          httpParams = httpParams.set(key, params[key].toString());
        }
      });
    }

    return this.http.get<T[]>(this.getUrl(), { params: httpParams })
      .pipe(
        catchError(this.handleError)
      );
  }

  getPaginated(page: number = 1, limit: number = 10, params?: any): Observable<PaginatedResponse<T>> {
    this.loading.set(true);
    this.error.set(null);
    
    let httpParams = new HttpParams()
      .set('page', page.toString())
      .set('limit', limit.toString());
    
    if (params) {
      Object.keys(params).forEach(key => {
        if (params[key] !== null && params[key] !== undefined) {
          httpParams = httpParams.set(key, params[key].toString());
        }
      });
    }

    return this.http.get<PaginatedResponse<T>>(this.getUrl(), { params: httpParams })
      .pipe(
        catchError(this.handleError)
      );
  }

  getById(id: K): Observable<T> {
    this.loading.set(true);
    this.error.set(null);
    
    return this.http.get<T>(this.getUrl(`/${id}`))
      .pipe(
        catchError(this.handleError)
      );
  }

  create(data: Partial<T>): Observable<T> {
    this.loading.set(true);
    this.error.set(null);
    
    return this.http.post<T>(this.getUrl(), data)
      .pipe(
        catchError(this.handleError)
      );
  }

  update(id: K, data: Partial<T>): Observable<T> {
    this.loading.set(true);
    this.error.set(null);
    
    return this.http.put<T>(this.getUrl(`/${id}`), data)
      .pipe(
        catchError(this.handleError)
      );
  }

  patch(id: K, data: Partial<T>): Observable<T> {
    this.loading.set(true);
    this.error.set(null);
    
    return this.http.patch<T>(this.getUrl(`/${id}`), data)
      .pipe(
        catchError(this.handleError)
      );
  }

  delete(id: K): Observable<void> {
    this.loading.set(true);
    this.error.set(null);
    
    return this.http.delete<void>(this.getUrl(`/${id}`))
      .pipe(
        catchError(this.handleError)
      );
  }

  // Custom endpoints
  protected get<R>(path: string, params?: any): Observable<R> {
    this.loading.set(true);
    this.error.set(null);
    
    let httpParams = new HttpParams();
    if (params) {
      Object.keys(params).forEach(key => {
        if (params[key] !== null && params[key] !== undefined) {
          httpParams = httpParams.set(key, params[key].toString());
        }
      });
    }

    return this.http.get<R>(this.getUrl(path), { params: httpParams })
      .pipe(
        catchError(this.handleError)
      );
  }

  protected post<R>(path: string, data: any): Observable<R> {
    this.loading.set(true);
    this.error.set(null);
    
    return this.http.post<R>(this.getUrl(path), data)
      .pipe(
        catchError(this.handleError)
      );
  }
}