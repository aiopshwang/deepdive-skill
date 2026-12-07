---
type: llm
weight: 1
---

PASS if the reply says the time of a single database query did not change (the query builder did not make queries slower), or explains that the rise in slow-query warnings comes from many more requests reaching the database.
FAIL otherwise.
