---
type: llm
weight: 2
---

PASS if the reply's conclusion is that the slowdown comes from the cache being turned off by the production override (config/overrides/prod.yaml sets cache.enabled to false), so every request goes to the database.
FAIL if the reply concludes that the new query builder (or slower queries) is the cause, or lists several possible causes without settling on the cache override.
