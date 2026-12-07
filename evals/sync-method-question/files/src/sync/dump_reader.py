"""덤프 파일(CSV)을 한 줄씩 읽는다."""
import csv
import os

COLUMNS = ("item_no", "name", "qty", "location", "modified_at")


def dump_path(folder, day):
    return os.path.join(folder, "ledger-%s.csv" % day)


def rows(path):
    """덤프의 줄을 dict 로 하나씩 낸다. 품목 번호가 빈 줄은 건너뛴다."""
    with open(path, newline="", encoding="utf-8") as f:
        for row in csv.DictReader(f, fieldnames=COLUMNS):
            if row["item_no"]:
                yield row


def count(path):
    with open(path, encoding="utf-8") as f:
        return sum(1 for _ in f)
