"""인사말을 만든다."""


def greet(name, polite=True):
    """이름을 받아 인사말을 돌려준다."""
    if polite:
        return "안녕하세요, %s 님." % name
    return "안녕, %s." % name
