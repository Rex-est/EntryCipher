import { inject } from '@angular/core';
import { CanActivateFn, Router } from '@angular/router';

export const authGuard: CanActivateFn = (route) => {
  const router = inject(Router);
  const token = sessionStorage.getItem('token');
  const userRole = sessionStorage.getItem('user_role');

  if (!token) {
    router.navigate(['/login']);
    return false;
  }

  const requiredRole = route.data?.['role'] as string | string[] | undefined;

  const allowedRoles = Array.isArray(requiredRole)
    ? requiredRole
    : requiredRole
      ? [requiredRole]
      : [];

  if (allowedRoles.length > 0 && (!userRole || !allowedRoles.includes(userRole))) {
    router.navigate(['/login']);
    return false;
  }

  return true;
};