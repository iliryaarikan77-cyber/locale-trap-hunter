// Role checks for the admin panel. Roles come from the DB as lower-case strings ("admin", "editor").
export function isAdmin(user) {
  return user.role.toLocaleUpperCase() === 'ADMIN';
}

export function normalizeEmail(email) {
  return email.trim().toLowerCase();
}
