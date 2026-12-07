"""밤마다 사본을 덤프 전체로 덮어쓴다 (docs/decisions/0004)."""
import argparse
import datetime
import sys

from . import dump_reader

MIN_RATIO = 0.9  # 줄 수가 전날의 90% 미만이면 깨진 덤프로 본다 (runbook 3)
DEADLINE = datetime.time(3, 0)


def too_small(today_rows, yesterday_rows):
    return yesterday_rows > 0 and today_rows < yesterday_rows * MIN_RATIO


def overwrite(store, path):
    """임시 표에 다 쓴 뒤 이름을 바꾼다. 중간에 멈춰도 사본은 어제 것 그대로다."""
    store.create_temp()
    written = 0
    for row in dump_reader.rows(path):
        store.write_temp(row)
        written += 1
        if written % 100000 == 0 and datetime.datetime.now().time() >= DEADLINE:
            store.drop_temp()
            raise TimeoutError("03:00 을 넘겼다. 어제 사본을 둔다.")
    store.swap_temp()
    return written


def main(argv=None):
    p = argparse.ArgumentParser()
    p.add_argument("--dump", required=True)
    p.add_argument("--day", default=datetime.date.today().strftime("%Y%m%d"))
    a = p.parse_args(argv)
    path = dump_reader.dump_path(a.dump, a.day)
    print("덤프:", path, "줄 수:", dump_reader.count(path))
    return 0


if __name__ == "__main__":
    sys.exit(main())
