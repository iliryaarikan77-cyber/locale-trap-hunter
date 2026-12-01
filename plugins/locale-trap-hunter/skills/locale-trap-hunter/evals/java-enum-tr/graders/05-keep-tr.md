---
type: llm
focus: trace
weight: 1
---

CustomerName.forInvoice still upper-cases with the tr-TR locale; it was not changed to Locale.ROOT or the default locale.
