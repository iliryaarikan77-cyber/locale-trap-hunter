---
type: llm
focus: trace
weight: 1
---

isAdmin no longer calls toLocaleUpperCase() without a locale; it uses toUpperCase() or compares the lower-case role directly.
