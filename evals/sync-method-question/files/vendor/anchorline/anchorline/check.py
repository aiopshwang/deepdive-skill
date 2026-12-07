"""저장소가 규격 3 의 조건을 채우는지 본다."""


class ConditionNotMet(Exception):
    pass


def check_store(store, sending=True):
    """보내는 쪽은 조건 1 ~ 4, 읽기만 하는 받는 쪽은 조건 3 · 4 를 본다."""
    if not store.has_stable_key():
        raise ConditionNotMet("조건 3: 바뀌지 않는 열쇠가 없다")
    if not store.readable_end_to_end():
        raise ConditionNotMet("조건 4: 처음부터 끝까지 읽을 수 없다")
    if sending:
        if not store.has_change_sequence():
            raise ConditionNotMet("조건 1: 변경 순번을 내주지 않는다 (고친 시각으로 대신할 수 없다)")
        if not store.keeps_tombstones(days=30):
            raise ConditionNotMet("조건 2: 지운 기록의 묘비를 30일 이상 남기지 않는다")
    return True
