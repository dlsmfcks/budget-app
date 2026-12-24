import json
import os
import tempfile
from pathlib import Path
from typing import Iterator, Iterable

from .models import Transaction


class TransactionRepository:

    def __init__(self, data_dir: str = "data") -> None:
        self.data_dir = Path(data_dir)
        self.file_path = self.data_dir / "transactions.jsonl"

        self.data_dir.mkdir(parents=True, exist_ok=True)
        self.file_path.touch(exist_ok=True)

    def iter_transactions(self) -> Iterator[Transaction]:

        with self.file_path.open("r", encoding="utf-8") as file:
            for line in file:
                if line.strip():
                    data = json.loads(line)
                    yield Transaction.from_dict(data)

    def _rewrite(self, transactions: Iterable[Transaction]) -> None:
        temp_path = None

        try:
            with tempfile.NamedTemporaryFile(
                mode="w",
                encoding="utf-8",
                dir=self.data_dir,
                delete=False
            ) as file:

                temp_path = Path(file.name)

                for transaction in transactions:
                    file.write(
                        json.dumps(
                            transaction.to_dict(),
                            ensure_ascii=False
                        ) + "\n"
                    )

                file.flush()
                os.fsync(file.fileno())

            os.replace(temp_path, self.file_path)

        finally:
            if temp_path is not None:
                temp_path.unlink(missing_ok=True)

    def add(self, transaction: Transaction) -> None:

        def insert_transaction() -> Iterator[Transaction]:
            inserted = False

            for current in self.iter_transactions():

                if current.id == transaction.id:
                    raise ValueError("이미 존재하는 거래 ID입니다.")

                if not inserted and transaction.date >= current.date:
                    yield transaction
                    inserted = True

                yield current

            if not inserted:
                yield transaction

        self._rewrite(insert_transaction())

    def find_by_id(self, transaction_id: str) -> Transaction:

        for transaction in self.iter_transactions():
            if transaction.id == transaction_id:
                return transaction

        raise ValueError("존재하지 않는 거래 ID입니다.")

    def update(self, transaction: Transaction) -> None:

        def updated_transactions() -> Iterator[Transaction]:
            found = False
            inserted = False

            for current in self.iter_transactions():

                if current.id == transaction.id:
                    found = True
                    continue

                if not inserted and transaction.date >= current.date:
                    yield transaction
                    inserted = True

                yield current

            if not found:
                raise ValueError("존재하지 않는 거래 ID입니다.")

            if not inserted:
                yield transaction

        self._rewrite(updated_transactions())

    def delete(self, transaction_id: str) -> None:

        def remaining_transactions() -> Iterator[Transaction]:
            found = False

            for transaction in self.iter_transactions():

                if transaction.id == transaction_id:
                    found = True
                    continue

                yield transaction

            if not found:
                raise ValueError("존재하지 않는 거래 ID입니다.")

        self._rewrite(remaining_transactions())

    def add_many(self, transactions: list[Transaction]) -> None:

        from heapq import merge

        new_transactions = sorted(
            transactions,
            key=lambda tx: tx.date,
            reverse=True
        )

        new_ids = {tx.id for tx in new_transactions}

        if len(new_ids) != len(new_transactions):
            raise ValueError("중복된 거래 ID가 존재합니다.")

        def existing_transactions() -> Iterator[Transaction]:

            for tx in self.iter_transactions():

                if tx.id in new_ids:
                    raise ValueError("이미 존재하는 거래 ID입니다.")

                yield tx

        merged = merge(
            new_transactions,
            existing_transactions(),
            key=lambda tx: tx.date,
            reverse=True
        )

        self._rewrite(merged)

class CategoryStore:
        DEFAULT_CATEGORIES = [
                "food",
                "transport",
                "rent",
                "salary",
                "shopping",
                "other"
        ]

        def __init__(self, data_dir: str =  "data") -> None:
            self.data_dir = Path(data_dir)
            self.file_path = self.data_dir / "categories.jsonl"

            self.data_dir.mkdir(parents = True, exist_ok = True)

            if not self.file_path.exists() or self.file_path.stat().st_size == 0:
                with self.file_path.open("w", encoding="utf-8") as file:
                    for category in self.DEFAULT_CATEGORIES:
                            file.write(
                                json.dumps(
                                    {"name": category},
                                        ensure_ascii=False
                                ) + "\n"
                            )
        def get_categories(self) -> list[str]:
            categories = []

            with self.file_path.open("r", encoding="utf-8") as file:
                for line in file:
                    if line.strip():
                        data = json.loads(line)
                        categories.append(data["name"])
            return categories
        
        def exists(self, category: str) -> bool:
            return category in self.get_categories()

        def _rewrite(self, categories: list[str]) -> None:
            temp_path = None
        
            try:
                with tempfile.NamedTemporaryFile(
                    mode="w",
                    encoding="utf-8",
                    dir=self.data_dir,
                    delete=False
                ) as file:

                    temp_path = Path(file.name)

                    for category in categories:
                        file.write(
                            json.dumps(
                                {"name": category},
                                ensure_ascii=False
                            ) + "\n"
                        )

                    file.flush()
                    os.fsync(file.fileno())
                os.replace(temp_path, self.file_path)
            finally:
                if temp_path is not None:
                    temp_path.unlink(missing_ok=True)

        def add(self, category: str) -> None:
            categories = self.get_categories()

            if category in categories:
                raise ValueError("이미 존재하는 카테고리입니다.")

            categories.append(category)

            self._rewrite(categories)

        def remove(self, category: str) -> None:
            categories = self.get_categories()

            if category not in categories:
                raise ValueError("존재하지 않는 카테고리입니다.")

            if len(categories) == 1:
                raise ValueError("최소 하나의 카테고리는 유지해야 합니다.")
            
            categories.remove(category)

            self._rewrite(categories)


class BudgetStore:

    def __init__(self, data_dir: str = "data") -> None:
        self.data_dir = Path(data_dir)
        self.file_path = self.data_dir / "budgets.jsonl"

        self.data_dir.mkdir(parents=True, exist_ok=True)
        self.file_path.touch(exist_ok=True)

    def get_budgets(self) -> dict[str, int]:

        budgets = {}

        with self.file_path.open("r", encoding="utf-8") as file:
            for line in file:
                if line.strip():
                    data = json.loads(line)
                    budgets[data["month"]] = data["amount"]

        return budgets

    def get_budget(self, month: str) -> int | None:
        return self.get_budgets().get(month)

    def set_budget(self, month: str, amount: int) -> None:

        budgets = self.get_budgets()

        budgets[month] = amount

        temp_path = None

        try:
            with tempfile.NamedTemporaryFile(
                mode="w",
                encoding="utf-8",
                dir=self.data_dir,
                delete=False
            ) as file:

                temp_path = Path(file.name)

                for month, amount in budgets.items():
                    file.write(
                        json.dumps({
                            "month": month,
                            "amount": amount
                        }, ensure_ascii=False) + "\n"
                    )

                file.flush()
                os.fsync(file.fileno())

            os.replace(temp_path, self.file_path)

        finally:
            if temp_path is not None:
                temp_path.unlink(missing_ok=True)