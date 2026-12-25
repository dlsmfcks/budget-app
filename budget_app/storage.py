import json
import os
import tempfile

from pathlib import Path
from typing import Iterable


# 공통 JSONL 안전 저장 함수
def atomic_write_jsonl(
    file_path: Path,
    records: Iterable[dict]
) -> None:

    file_path.parent.mkdir(parents=True, exist_ok=True)

    temp_path = None

    try:
        with tempfile.NamedTemporaryFile(
            mode="w",
            encoding="utf-8",
            dir=file_path.parent,
            delete=False
        ) as file:

            temp_path = Path(file.name)

            for record in records:
                file.write(
                    json.dumps(record, ensure_ascii=False) + "\n"
                )

            file.flush()
            os.fsync(file.fileno())

        # 저장 완료 후 기존 파일 교체
        os.replace(temp_path, file_path)

    finally:
        if temp_path is not None:
            temp_path.unlink(missing_ok=True)