import sys
import csv

from functools import wraps
from typing import Callable, ParamSpec


P = ParamSpec("P")


def handle_errors(
    func: Callable[P, int]
) -> Callable[P, int]:

    @wraps(func)
    def wrapper(*args: P.args, **kwargs: P.kwargs) -> int:

        try:
            return func(*args, **kwargs)

        except (ValueError, OSError, EOFError, csv.Error) as error:
            print(f"[오류] {error}", file=sys.stderr)
            print("[힌트] 입력값 또는 저장 파일을 확인하세요.",
                  file=sys.stderr)
            return 1

        except KeyboardInterrupt:
            print("\n[안내] 실행이 취소되었습니다.")
            return 1

        except Exception as error:
            print(f"[오류] {type(error).__name__}: {error}",
                  file=sys.stderr)
            print("[힌트] 프로그램 코드 및 데이터 파일을 확인하세요.",
                  file=sys.stderr)
            return 1

    return wrapper