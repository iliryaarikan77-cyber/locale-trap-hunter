---
tags: [locale-trap-hunter]
max_turns: 30
timeout_seconds: 900
allowed_tools: [Read, Glob, Grep, Skill, Write, Edit, Bash]
---

Blogumuzda iki tuhaf sorun var: "Işık ve Gölge" başlıklı yazının adresi /isk-ve-golge çıkıyor, bir de sitede "ılık" diye aratınca başlığı "ILIK SU İLE DEMLEME" olan yazı gelmiyor. Kod blog/text.py içinde, testler tests/ altında. Düzeltir misin? Mevcut testler bozulmasın.

Input files: blog/text.py, tests/test_text.py
