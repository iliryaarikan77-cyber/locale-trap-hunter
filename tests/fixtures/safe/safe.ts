export const roleKey = (r: string) => r.toLocaleUpperCase('en-US');
export const nameUpper = (r: string) => r.toLocaleUpperCase('tr-TR');
export const label = (n: number) => n.toLocaleString('tr-TR');
export const fmt = new Intl.NumberFormat('tr-TR');
export const byName = (a: User, b: User) => a.name.localeCompare(b.name, 'tr');
export const isName = (s: string) => /^[\p{L} '-]+$/u.test(s);
