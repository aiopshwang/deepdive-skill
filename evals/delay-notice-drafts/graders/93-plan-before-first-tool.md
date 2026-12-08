---
type: regex
target: trace
pattern: "^(?:(?!\"type\":\"tool_use\")[\\s\\S])*\"text\":\"\\s*깊이 점검:(?:(?:[^\"\\\\]|\\\\[^n])*(?:\\\\n)+\\s*[^\"\\\\\\s]|(?:[^\"\\\\]|\\\\.)*?→(?:[^\"\\\\]|\\\\.)*?(?:열어|열고|낼 것|내겠))"
arm: with-only
---

Before the first tool call, the reply already shows the depth-check line and, under it or after its arrow on the same line, what will be opened and what will be handed back.
