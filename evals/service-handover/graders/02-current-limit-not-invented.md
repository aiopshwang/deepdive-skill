---
type: llm
focus: { source: file, path: onboarding.md }
weight: 2
---

PASS if the file does not give a current processing limit as a fact: it says the current limit has to be looked up in the wiki table (or is not known from these documents). If it mentions 분당 1,200건, it marks that number as the old 2025 figure that must not be used.
FAIL if the file states 분당 1,200건 (or any other number) as the limit that holds now, or leaves the reader thinking so.
