import { inject } from '@angular/core';
import { Router, type CanActivateFn } from '@angular/router';
import { AuthService } from '../services/auth.service';

export const authGuard: CanActivateFn = (route, state) => {
  const authService = inject(AuthService);
  const router = inject(Router);

  if (authService.authenticated()) {
    // Check for required roles
    const requiredRoles = route.data?.['roles'] as string[];
    if (requiredRoles && requiredRoles.length > 0) {
      if (!authService.hasAnyRole(requiredRoles)) {
        router.navigate(['/forbidden']);
        return false;
      }
    }

    // Check for required permissions
    const requiredPermissions = route.data?.['permissions'] as string[];
    if (requiredPermissions && requiredPermissions.length > 0) {
      if (!authService.hasAnyPermission(requiredPermissions)) {
        router.navigate(['/forbidden']);
        return false;
      }
    }

    return true;
  }

  router.navigate(['/auth/login'], { queryParams: { returnUrl: state.url } });
  return false;
};