import sys
import csv

from functools import wraps
from typing import Callable, ParamSpec
from time import perf_counter
from .logger import write_log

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

# 실행 로그 및 실행 시간 측정 데코레이터
def log_execution(
    func: Callable[P, int]
) -> Callable[P, int]:

    @wraps(func)
    def wrapper(*args: P.args, **kwargs: P.kwargs) -> int:

        start = perf_counter()
        exit_code = 1

        write_log(f"START function={func.__name__}")

        try:
            exit_code = func(*args, **kwargs)

            return exit_code

        except SystemExit as error:

            if error.code is None:
                exit_code = 0
            elif isinstance(error.code, int):
                exit_code = error.code
            else:
                exit_code = 1

            raise

        finally:

            elapsed = perf_counter() - start

            write_log(
                f"END function={func.__name__} "
                f"exit_code={exit_code} "
                f"elapsed={elapsed:.6f}s"
            )

    return wrapper