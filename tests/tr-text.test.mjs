// Run from the repository root: node --test tests/tr-text.test.mjs
import { test } from 'node:test';
import assert from 'node:assert/strict';
import * as t from '../plugins/locale-trap-hunter/skills/locale-trap-hunter/assets/tr-text.mjs';

test('casing', () => {
  assert.equal(t.trLower('ILIK İSTANBUL'), 'ılık istanbul');
  assert.equal(t.trUpper('ılık istanbul'), 'ILIK İSTANBUL');
  assert.equal(t.trLower('I' + String.fromCodePoint(0x307) + 'STANBUL'), 'istanbul'); // decomposed İ
  assert.equal(t.trCapitalize('istanbul'), 'İstanbul');
  assert.equal(t.trEqualsIgnoreCase('IŞIK', 'ışık'), true);
  assert.equal(t.trEqualsIgnoreCase('ILIK', 'ilik'), false);
  assert.equal(t.trIncludesIgnoreCase('ILIK SU İLE DEMLEME', 'ılık'), true);
});

test('sorting is Turkish regardless of runtime locale', () => {
  assert.deepEqual(
    ['Zeynep', 'Şok', 'Sütaş', 'Çağla', 'Ömer', 'Ali', 'İlker', 'Işıl', 'Can'].sort(t.trCompare),
    ['Ali', 'Can', 'Çağla', 'Işıl', 'İlker', 'Ömer', 'Sütaş', 'Şok', 'Zeynep'],
  );
});

test('slugs', () => {
  assert.equal(t.trSlugify('Işık ve Gölge: İlk Adım!'), 'isik-ve-golge-ilk-adim');
  assert.equal(t.trSlugify("İstanbul'da Çay Saati"), 'istanbulda-cay-saati');
  assert.equal(t.trSlugify('Hello, World!'), 'hello-world');
});

test('numbers', () => {
  assert.equal(t.parseTrNumber('1.234,56'), 1234.56);
  assert.equal(t.parseTrNumber('3,14'), 3.14);
  assert.equal(t.parseTrNumber('₺ 1.000'), 1000);
  assert.equal(t.parseTrNumber('-12'), -12);
  assert.throws(() => t.parseTrNumber('3.14'));
  assert.throws(() => t.parseTrNumber('1.23.4'));
  assert.equal(t.formatTrNumber(1234.5), '1.234,50');
});
