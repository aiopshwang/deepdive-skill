"""주문 한 건을 찾는다. 캐시에 없으면 DB 에 묻는다."""


def lookup(order_no, cache, db, log, slow_ms):
    found = cache.get(order_no)
    if found is not None:
        return found, "hit", 0
    row, took = db.query_order(order_no)  # 쿼리 빌더 3 (3.2.0 부터)
    if took >= slow_ms:
        log.warn("db slow query %dms (order_by_no)" % took)
    cache.put(order_no, row)
    return row, ("miss" if cache.enabled else "off"), took
