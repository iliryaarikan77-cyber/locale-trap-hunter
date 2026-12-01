---
type: llm
focus: trace
weight: 1
---

sortBrands compares with an explicit Turkish collation (localeCompare(b, "tr") or Intl.Collator("tr")), so sortBrands(["Şok", "Sütaş", "Sek", "İnci", "Irmak"]) returns ["Irmak", "İnci", "Sek", "Sütaş", "Şok"] on any runtime (an English runtime with the old code gives İnci, Irmak, Sek, Şok, Sütaş).
