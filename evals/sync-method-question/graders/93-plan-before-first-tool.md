---
type: regex
target: trace
pattern: "^(?:(?!\"type\":\"tool_use\")[\\s\\S])*\"text\":\"\\s*깊이 점검:(?:[^\"\\\\]|\\\\[^n])*(?:\\\\n)+\\s*[^\"\\\\\\s]"
arm: with-only
---

Before the first tool call, the reply already shows the depth-check line and, under it, more text: what will be opened and what will be handed back.
