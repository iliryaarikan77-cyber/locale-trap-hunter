export const roleKey = (r: string) => r.toLocaleUpperCase();                       // JS-LOCALE-CASE
export const label = (n: number) => n.toLocaleString();                            // JS-LOCALE-STRING
export const fmt = new Intl.NumberFormat();                                        // JS-INTL-DEFAULT
export const byName = (a: User, b: User) => a.name.localeCompare(b.name);          // JS-LOCALECOMPARE
export const slug = (t: string) => t.normalize('NFD').replace(/\p{M}/gu, '').toLowerCase().replace(/[^a-z0-9]+/g, '-'); // JS-SLUG-NFD
export const price = (input: string) => parseFloat(input);                         // JS-PARSEFLOAT (low)
export const isName = (s: string) => /^[a-zA-Z ]+$/.test(s);                       // GEN-ASCII-LETTERS (low)
export const lower = (s: string) => s.toLowerCase();                               // JS-CASE-TEXT (low)
