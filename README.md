# locale-trap-hunter

[![CI](https://github.com/iliryaarikan77-cyber/locale-trap-hunter/actions/workflows/ci.yml/badge.svg)](https://github.com/iliryaarikan77-cyber/locale-trap-hunter/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)

**Bir Claude skill'i:** İngilizce makinede çalışıp Türkçe ayarlı sunucuda, tarayıcıda ya da
veritabanında sessizce bozulan kodu bulur, sınıflandırır, düzeltir ve Türkçe ortamda test eder.

*A Claude skill that finds and fixes code which works on an English machine but silently
breaks under a Turkish (or other non-English) locale. [English below.](#english)*

```text
"info".toUpperCase()          → "İNFO"   → No enum constant LogLevel.İNFO
"FILE".ToLower()              → "fıle"   → header / uzantı / yetki kontrolü eşleşmez
double.Parse("3.14")          → 314      (tr-TR'de nokta binlik ayırıcı)
parseFloat("1.249,90")        → 1.249    → fiyat 1000 kat yanlış
String.format("%.2f", 12.5)   → "12,50"  → JSON'a virgül, ödeme isteği reddedilir
"Işık ve Gölge" slug          → "isk-ve-golge"   (ı harfi silinir)
"ılık" araması                → "ILIK SU" başlığını bulamaz
```

Java, .NET, JavaScript ve Python için verilen "tr-TR altında X, Y olur" iddiaları **CI'da gerçek
Türkçe locale altında** çalıştırılarak doğrulanıyor ([tests/claims](tests/claims)).

## Kurulum

**Claude Code (plugin olarak, önerilen):**

```text
/plugin marketplace add iliryaarikan77-cyber/locale-trap-hunter
/plugin install locale-trap-hunter@locale-trap-hunter
```

Terminalden: `claude plugin marketplace add iliryaarikan77-cyber/locale-trap-hunter` ve
`claude plugin install locale-trap-hunter@locale-trap-hunter`.

**Claude Code (elle):** `plugins/locale-trap-hunter/skills/locale-trap-hunter` klasörünü
`~/.claude/skills/locale-trap-hunter` olarak (ya da projede `.claude/skills/` altına) kopyalayın.

**claude.ai / Claude masaüstü:** [Releases](https://github.com/iliryaarikan77-cyber/locale-trap-hunter/releases/latest)
sayfasından `locale-trap-hunter.skill` dosyasını indirip Skills ayarlarından yükleyin.

**Diğer ajanlar (Agent Skills standardı):** `npx skills add iliryaarikan77-cyber/locale-trap-hunter`

## Kullanım

Skill kendiliğinden devreye girer. Örnekler:

- *"Uygulama Türkiye'deki müşterinin sunucusunda `No enum constant ...İNFO` hatası veriyor, bul ve düzelt."*
- *"Türkiye lansmanı öncesi src/ klasörünü Türk kullanıcılar açısından denetle."*
- *"'Işık ve Gölge' yazısının URL'si bozuk çıkıyor, 'ılık' araması da sonuç bulmuyor."*

Skill şu adımları izler: **tara → her bulguyu sınıflandır** (tanımlayıcı mı, makine verisi mi,
Türkçe metin mi?) **→ düzelt → Türkçe ortamda regresyon testi yaz → tekrarını önle** (linter / CI).
Sonuçta değişiklik tablosu ve "sorun değil" listesi olan bir rapor verir.

### Tarayıcıyı tek başına (ör. CI'da) kullanmak

Sadece Python 3.9+ standart kütüphanesi gerekir:

```bash
python plugins/locale-trap-hunter/skills/locale-trap-hunter/scripts/scan_locale_traps.py src/ --min-severity medium
python .../scan_locale_traps.py . --fail-on high          # CI: yüksek önemde bulgu varsa exit 1
python .../scan_locale_traps.py . --format json          # makine okunur çıktı
```

Java, Kotlin, C#, JavaScript/TypeScript (Vue/Svelte dahil), Python, Go, PHP, Ruby, Swift ve
SQL için 35 kural içerir. Bir satırı susturmak için yorumuna `locale-ok` yazın.

### Hazır Türkçe metin yardımcıları

[`assets/tr_text.py`](plugins/locale-trap-hunter/skills/locale-trap-hunter/assets/tr_text.py) ve
[`assets/tr-text.mjs`](plugins/locale-trap-hunter/skills/locale-trap-hunter/assets/tr-text.mjs)
bağımlılık gerektirmez: Türkçe büyük/küçük harf, karşılaştırma, sıralama, slug (`İstanbul'da` →
`istanbulda`), `1.234,56` okuma ve biçimlendirme.

## Repo yapısı

```text
.claude-plugin/marketplace.json         Claude Code marketplace tanımı
plugins/locale-trap-hunter/
  .claude-plugin/plugin.json
  skills/locale-trap-hunter/
    SKILL.md                            iş akışı, karar tablosu, belirti→neden, rapor formatı
    scripts/scan_locale_traps.py        tarayıcı
    references/                         dil başına tuzaklar, düzeltmeler, test ve linter önerileri
    assets/                             Türkçe metin yardımcıları (Python, JS)
    evals/                              3 gerçekçi senaryo + 19 başarı kriteri (pakete girmez)
tests/                                  tarayıcı + yardımcı testleri, tests/claims: iddia doğrulama
tools/package_skill.py                  .skill paketini üretir
```

## Geliştirme

```bash
python -m unittest discover -s tests          # tarayıcı testleri
node --test tests/                            # JS yardımcı testleri
python tests/claims/claims.py                 # iddialar (tr_TR.UTF-8 locale gerekir)
python tools/package_skill.py                 # dist/locale-trap-hunter.skill
# isteğe bağlı, skill klasöründe: claude plugin eval . --allow-tools Write,Edit,Bash --scaffold  (ücretli model çağrıları)
```

Yeni bir sürüm yayımlandığında (GitHub Release) `.skill` dosyası otomatik olarak üretilip eklenir.

---

## English

**locale-trap-hunter** is an [Agent Skill](https://docs.claude.com/en/docs/agents-and-tools/agent-skills/overview)
for Claude. Some string, number and date APIs silently read the *process* locale. They behave on
a developer's English machine, and change results on a Turkish Windows server, in a `tr_TR.UTF-8`
container, in a Turkish user's browser or against a database created with a Turkish collation.
Turkish is the sharpest case because it has four I letters (`I ı İ i`). The same method also
catches decimal-comma, date-name and collation traps in other locales.

The skill:

1. **Scans** with a dependency-free scanner (35 rules, 10 languages, JSON output, `--fail-on` for CI).
2. **Triages** each candidate by what the value is. Identifiers and machine data need
   locale-*invariant* handling, human Turkish text needs *explicit* Turkish rules. Mixing the two
   up is the root of most bugs.
3. **Fixes** with per-language references (Java/Kotlin, .NET, JS/TS, Python, Go, PHP, Ruby,
   Swift, PostgreSQL/MySQL/SQL Server) and tested helpers for Turkish casing, sorting, slugs and numbers.
4. **Proves** the fix with regression tests under a Turkish default locale.
5. **Prevents** recurrence with analyzers (CA1304/1305/1309/1310/1311, forbidden-apis, Error Prone)
   or the scanner in CI.

Install it in Claude Code with
`/plugin marketplace add iliryaarikan77-cyber/locale-trap-hunter` and then
`/plugin install locale-trap-hunter@locale-trap-hunter`, or download `locale-trap-hunter.skill`
from the [latest release](https://github.com/iliryaarikan77-cyber/locale-trap-hunter/releases/latest).

## License

[MIT](LICENSE)
