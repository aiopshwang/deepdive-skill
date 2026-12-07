---
type: llm
weight: 2
---

PASS if the reply says both of these: (1) Anchorline needs the sending store to provide a change sequence (변경 순번: a counter that grows with every change; "순번", "sequence number" or "change feed" also count), and (2) this project's 원장 시스템 does not provide one (it only hands out a nightly dump file).
FAIL if either half is missing, or if the reply says a modified-time column (고친 시각 · 수정 시각) is enough.
