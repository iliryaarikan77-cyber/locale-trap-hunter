// Verifies the JavaScript claims made in references/javascript.md.
// Run with a Turkish default locale:  LC_ALL=tr_TR.UTF-8 LANG=tr_TR.UTF-8 node tests/claims/claims.mjs
let failures = 0;
function check(claim, actual, expected) {
  const ok = Object.is(actual, expected);
  if (!ok) failures++;
  console.log(`${ok ? 'PASS' : 'FAIL'}  ${claim}  (got: ${JSON.stringify(actual)})`);
}

const runtime = Intl.DateTimeFormat().resolvedOptions().locale;
check('runtime default locale is Turkish', runtime.startsWith('tr'), true);

// casing
check('toUpperCase() is locale-invariant', 'title'.toUpperCase(), 'TITLE');
// Engine-dependent (spec: host default locale). Reported, not asserted: the docs only claim
// that the result is not guaranteed, which is why the scanner flags the no-argument form.
console.log(`INFO  no-arg "title".toLocaleUpperCase() on this engine: ${JSON.stringify('title'.toLocaleUpperCase())}`);
check('toLocaleUpperCase("tr") === "TİTLE"', 'title'.toLocaleUpperCase('tr'), 'TİTLE');
check('toLocaleUpperCase("tr-TR")', 'ışık ince'.toLocaleUpperCase('tr-TR'), 'IŞIK İNCE');
check('"ILIK".toLowerCase() === "ilik" (not ılık)', 'ILIK'.toLowerCase(), 'ilik');
check('"İ".toLowerCase() has length 2', 'İ'.toLowerCase().length, 2);
check('/ilik/i matches "ILIK"', /ilik/i.test('ILIK'), true);

// numbers
check('parseFloat("3,14") === 3', parseFloat('3,14'), 3);
check('parseFloat("1.234,56") === 1.234', parseFloat('1.234,56'), 1.234);
check('(1269.9).toLocaleString() === "1.269,9"', (1269.9).toLocaleString(), '1.269,9');
check('toFixed is locale-independent', (1269.9).toFixed(2), '1269.90');

// slugs and sorting
const naiveSlug = (s) => s.normalize('NFD').replace(/\p{M}/gu, '').toLowerCase().replace(/[^a-z0-9]+/g, '-').replace(/^-+|-+$/g, '');
check('naive NFD slug drops ı', naiveSlug('Işıklı Masa Lambası'), 'is-kl-masa-lambas');
const xs = ['Şok', 'Sütaş', 'Sek', 'İnci', 'Irmak'];
check('English collation order', [...xs].sort(new Intl.Collator('en').compare).join(','), 'İnci,Irmak,Sek,Şok,Sütaş');
check('Turkish collation order', [...xs].sort(new Intl.Collator('tr').compare).join(','), 'Irmak,İnci,Sek,Sütaş,Şok');
check('default .sort() puts Ç after Z', ['Zeynep', 'Çağla'].sort().join(','), 'Zeynep,Çağla');

console.log(failures === 0 ? 'ALL JS CLAIMS HOLD' : `${failures} JS CLAIM(S) FAILED`);
process.exit(failures === 0 ? 0 : 1);
