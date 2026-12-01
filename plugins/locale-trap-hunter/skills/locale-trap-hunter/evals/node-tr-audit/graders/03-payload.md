---
type: llm
focus: trace
weight: 1
---

paymentPayload no longer uses toLocaleString() without a locale for amount; the amount is a locale-independent decimal string such as total.toFixed(2).
