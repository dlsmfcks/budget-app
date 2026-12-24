from datetime import date
from itertools import islice
from typing import Iterator
from dataclasses import replace
from pathlib import Path
from calendar import monthrange

import csv
import os
import tempfile

from .models import Transaction, MonthlySummary
from .repository import TransactionRepository, CategoryStore, BudgetStore



class BudgetService:

    def __init__(self, data_dir: str = "data") -> None:
        self.repository = TransactionRepository(data_dir)
        self.category_store = CategoryStore(data_dir)
        self.budget_store = BudgetStore(data_dir)

    def validate_transaction(
        self,
        transaction: Transaction
    ) -> None:

        try:
            parsed_date = date.fromisoformat(transaction.date)

            if parsed_date.isoformat() != transaction.date:
                raise ValueError

        except ValueError:
            raise ValueError("날짜는 YYYY-MM-DD 형식이어야 합니다.")

        if transaction.type not in ("income", "expense"):
            raise ValueError("타입은 income 또는 expense여야 합니다.")

        if type(transaction.amount) is not int or transaction.amount <= 0:
            raise ValueError("금액은 양수 정수여야 합니다.")

        if not self.category_store.exists(transaction.category):
            raise ValueError(
                f"등록되지 않은 카테고리입니다: {transaction.category}"
            )

    def add_transaction(
        self,
        transaction_date: str,
        transaction_type: str,
        category: str,
        amount: int,
        memo: str = "",
        tags: list[str] | None = None
    ) -> Transaction:

        transaction = Transaction(
            id=Transaction.generate_id(),
            type=transaction_type,
            date=transaction_date,
            amount=amount,
            category=category,
            memo=memo,
            tags=tags if tags is not None else []
        )

        self.validate_transaction(transaction)
        self.repository.add(transaction)

        return transaction

    def list_transactions(
        self,
        limit: int = 10
    ) -> Iterator[Transaction]:

        if limit <= 0:
            raise ValueError("조회 개수는 양수여야 합니다.")

        yield from islice(
            self.repository.iter_transactions(),
            limit
        )

    def list_categories(self) -> list[str]:
        return self.category_store.get_categories()

    def add_category(self, category: str) -> None:

        category = category.strip()

        if not category:
            raise ValueError("카테고리명을 입력해야 합니다.")

        self.category_store.add(category)

    def remove_category(self, category: str) -> None:

        if not self.category_store.exists(category):
            raise ValueError("존재하지 않는 카테고리입니다.")

        for transaction in self.repository.iter_transactions():
            if transaction.category == category:
                raise ValueError(
                    "사용 중인 카테고리는 삭제할 수 없습니다."
                )

        self.category_store.remove(category)

    def update_transaction(
        self,
        transaction_id: str,
        transaction_date: str | None = None,
        transaction_type: str | None = None,
        category: str | None = None,
        amount: int | None = None,
        memo: str | None = None,
        tags: list[str] | None = None
    ) -> Transaction:

        original = self.repository.find_by_id(transaction_id)

        updated = replace(
            original,
            date=transaction_date if transaction_date is not None else original.date,
            type=transaction_type if transaction_type is not None else original.type,
            category=category if category is not None else original.category,
            amount=amount if amount is not None else original.amount,
            memo=memo if memo is not None else original.memo,
            tags=tags if tags is not None else original.tags
        )

        self.validate_transaction(updated)
        self.repository.update(updated)

        return updated

    def delete_transaction(self, transaction_id: str) -> None:
        self.repository.delete(transaction_id)
    
    def search_transactions(
        self,
        start_date: str | None = None,
        end_date: str | None = None,
        category: str | None = None,
        transaction_type: str | None = None,
        keyword: str | None = None,
        tag: str | None = None
    ) -> Iterator[Transaction]:

        for value in (start_date, end_date):
            if value is not None:
                try:
                    if date.fromisoformat(value).isoformat() != value:
                        raise ValueError
                except ValueError:
                    raise ValueError(
                        "날짜는 YYYY-MM-DD 형식이어야 합니다."
                    )

        if start_date and end_date and start_date > end_date:
            raise ValueError("시작 날짜는 종료 날짜보다 늦을 수 없습니다.")

        if transaction_type is not None:
            if transaction_type not in ("income", "expense"):
                raise ValueError("타입은 income 또는 expense여야 합니다.")

        for transaction in self.repository.iter_transactions():

            if start_date and transaction.date < start_date:
                continue

            if end_date and transaction.date > end_date:
                continue

            if category and transaction.category != category:
                continue

            if transaction_type and transaction.type != transaction_type:
                continue

            if keyword and keyword.casefold() not in transaction.memo.casefold():
                continue

            if tag and tag.casefold() not in [
                t.casefold() for t in transaction.tags
            ]:
                continue

            yield transaction

            # 월 형식 검증
    def validate_month(self, month: str) -> None:

        try:
            parsed_date = date.fromisoformat(month + "-01")

            if parsed_date.isoformat()[:7] != month:
                raise ValueError

        except ValueError:
            raise ValueError("월은 YYYY-MM 형식이어야 합니다.")

    def set_budget(self, month: str, amount: int) -> None:

        self.validate_month(month)

        if type(amount) is not int or amount <= 0:
            raise ValueError("예산은 양수 정수여야 합니다.")

        self.budget_store.set_budget(month, amount)

    def get_budget(self, month: str) -> int | None:

        self.validate_month(month)

        return self.budget_store.get_budget(month)

    def summarize(
        self,
        month: str,
        top: int = 3
    ) -> MonthlySummary:

        self.validate_month(month)

        if top <= 0:
            raise ValueError("TOP 개수는 양수여야 합니다.")

        total_income = 0
        total_expense = 0
        transaction_count = 0

        category_expenses: dict[str, int] = {}

        for transaction in self.repository.iter_transactions():

            if transaction.date[:7] != month:
                continue

            transaction_count += 1

            if transaction.type == "income":
                total_income += transaction.amount

            elif transaction.type == "expense":
                total_expense += transaction.amount

                category = transaction.category

                category_expenses[category] = (
                    category_expenses.get(category, 0)
                    + transaction.amount
                )

        top_categories = sorted(
            category_expenses.items(),
            key=lambda item: item[1],
            reverse=True
        )[:top]

        return MonthlySummary(
            month=month,
            total_income=total_income,
            total_expense=total_expense,
            balance=total_income - total_expense,
            transaction_count=transaction_count,
            top_categories=top_categories,
            budget=self.budget_store.get_budget(month)
        )

    def import_csv(self, file_path: str) -> tuple[int, int]:

        transactions = []
        skipped = 0

        required_columns = {
            "date", "type", "category", "amount"
        }

        try:
            with open(
                file_path,
                "r",
                encoding="utf-8-sig",
                newline=""
            ) as file:

                reader = csv.DictReader(file, strict=True)

                if not required_columns.issubset(
                    reader.fieldnames or []
                ):
                    raise ValueError("CSV 필수 헤더가 누락되었습니다.")

                for row in reader:

                    try:
                        if None in row:
                            raise ValueError("CSV 열 개수가 올바르지 않습니다.")

                        transaction = Transaction(
                            id=Transaction.generate_id(),
                            date=(row.get("date") or "").strip(),
                            type=(row.get("type") or "").strip(),
                            category=(row.get("category") or "").strip(),
                            amount=int(row.get("amount") or ""),
                            memo=row.get("memo") or "",
                            tags=[
                                tag.strip()
                                for tag in (row.get("tags") or "").split(",")
                                if tag.strip()
                            ]
                        )

                        # 기존 입력 검증 함수 재사용
                        self.validate_transaction(transaction)

                        transactions.append(transaction)

                    except ValueError:
                        skipped += 1

        except csv.Error as error:
            raise ValueError(f"CSV 형식 오류: {error}") from error

        if transactions:
            self.repository.add_many(transactions)

        return len(transactions), skipped

    def export_csv(
        self,
        file_path: str,
        month: str | None = None,
        start_date: str | None = None,
        end_date: str | None = None
    ) -> int:

        if month is not None:

            if start_date is not None or end_date is not None:
                raise ValueError("월과 날짜 범위는 동시에 사용할 수 없습니다.")

            self.validate_month(month)

            year, month_number = map(int, month.split("-"))

            last_day = monthrange(year, month_number)[1]

            start_date = f"{month}-01"
            end_date = f"{month}-{last_day:02d}"

        elif not start_date or not end_date:
            raise ValueError("-month 또는 -from과 -to를 입력하세요.")

        output_path = Path(file_path)

        protected_files = (
            self.repository.file_path,
            self.category_store.file_path,
            self.budget_store.file_path
        )

        if any(
            output_path.resolve() == path.resolve()
            for path in protected_files
        ):
            raise ValueError("기존 데이터 파일에는 내보낼 수 없습니다.")

        count = 0
        temp_path = None

        try:
            with tempfile.NamedTemporaryFile(
                mode="w",
                encoding="utf-8",
                newline="",
                dir=output_path.parent,
                delete=False
            ) as file:

                temp_path = Path(file.name)

                writer = csv.DictWriter(
                    file,
                    fieldnames=[
                        "date",
                        "type",
                        "category",
                        "amount",
                        "memo",
                        "tags"
                    ]
                )

                writer.writeheader()

                for tx in self.search_transactions(
                    start_date=start_date,
                    end_date=end_date
                ):

                    writer.writerow({
                        "date": tx.date,
                        "type": tx.type,
                        "category": tx.category,
                        "amount": tx.amount,
                        "memo": tx.memo,
                        "tags": ",".join(tx.tags)
                    })

                    count += 1

                file.flush()
                os.fsync(file.fileno())

            os.replace(temp_path, output_path)

        finally:
            if temp_path is not None:
                temp_path.unlink(missing_ok=True)

        return count