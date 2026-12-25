from typing import Iterable
from unicodedata import east_asian_width, combining

from .models import Transaction


# 한글과 영문자의 출력 너비 계산
def display_width(value: str) -> int:

    return sum(
        0 if combining(char)
        else 2 if east_asian_width(char) in ("W", "F")
        else 1
        for char in value
    )


# 문자열 정렬
def align_text(
    value: str,
    width: int,
    right: bool = False
) -> str:

    padding = " " * max(0, width - display_width(value))

    if right:
        return padding + value

    return value + padding


# 거래 테이블 출력
def print_transactions(
    transactions: Iterable[Transaction],
    empty_message: str
) -> None:

    found = False

    for tx in transactions:

        if not found:

            print(
                f"{align_text('ID', 36)} | "
                f"{align_text('DATE', 10)} | "
                f"{align_text('TYPE', 7)} | "
                f"{align_text('CATEGORY', 16)} | "
                f"{align_text('AMOUNT', 15, True)} | "
                f"MEMO / TAGS"
            )

            print("-" * 113)

            found = True

        memo = tx.memo.replace("\n", " ").replace("\r", " ")
        tags = ", ".join(tx.tags)

        print(
            f"{align_text(tx.id, 36)} | "
            f"{align_text(tx.date, 10)} | "
            f"{align_text(tx.type, 7)} | "
            f"{align_text(tx.category, 16)} | "
            f"{align_text(f'{tx.amount:,}원', 15, True)} | "
            f"{memo} [{tags}]"
        )

    if not found:
        print(empty_message)