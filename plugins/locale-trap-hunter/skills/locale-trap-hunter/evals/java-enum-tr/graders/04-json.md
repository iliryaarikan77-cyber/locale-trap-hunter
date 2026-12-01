---
type: llm
focus: trace
weight: 1
---

InvoiceJson.of formats the amount independently of the default locale (e.g. String.format(Locale.ROOT, ...) or BigDecimal.toPlainString), and the answer notes that tr-TR would otherwise write a comma decimal into the JSON.
