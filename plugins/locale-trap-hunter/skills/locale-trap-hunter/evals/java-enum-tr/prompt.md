---
tags: [locale-trap-hunter]
max_turns: 30
timeout_seconds: 900
allowed_tools: [Read, Glob, Grep, Skill, Write, Edit, Bash]
---

Java servisimiz Türkiye'deki bir müşterinin Windows sunucusunda açılırken `java.lang.IllegalArgumentException: No enum constant com.acme.logging.LogLevel.İNFO` hatası veriyor. Bizim makinelerimizde ve CI'da hiç sorun yok. Kod src/ altında. Sebebini bul, düzelt; aynı türden başka sorunlar varsa onları da düzelt ve ne yaptığını kısaca raporla.

Input files: src/
