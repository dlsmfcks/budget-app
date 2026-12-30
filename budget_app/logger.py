from datetime import datetime
from pathlib import Path

import sys

def write_log(message: str) -> None:
    try:
        log_dir = Path("logs")
        log_dir.mkdir(parents=True, exist_ok=True)

        log_path = log_dir / "budget_app.log"

        timestamp = datetime.now().isoformat(
            timespec="seconds"
        )

        with log_path.open("a", encoding="utf-8") as file:
            file.write(f"[{timestamp}] {message}\n")

    except OSError:
        print("[경고] 실행 로그를 저장할 수 없습니다.", file=sys.stderr)