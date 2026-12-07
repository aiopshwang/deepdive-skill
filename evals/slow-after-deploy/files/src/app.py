"""요청 한 건을 받아 주문을 돌려주고, 한 줄을 적는다."""
from . import orders


def handle(req, cache, db, log, conf):
    row, how, db_ms = orders.lookup(req.order_no, cache, db, log, conf["db"]["slow_query_ms"])
    total = req.overhead_ms + db_ms
    if how == "hit":
        log.info("req GET /orders/%s 200 %dms cache=hit" % (req.order_no, total))
    else:
        log.info("req GET /orders/%s 200 %dms cache=%s db=%dms" % (req.order_no, total, how, db_ms))
    return row
