from datetime import date
from itertools import islice
from typing import Iterator
from dataclasses import replace
from pathlib import Path
from calendar import monthrange

import csv
import os
import tempfile

from .models import Transaction, MonthlySummary, RecurringRule
from datetime import datetime
from zipfile import ZipFile, ZIP_DEFLATED
from uuid import uuid5, NAMESPACE_URL


from .repository import(
    TransactionRepository,
    CategoryStore,
    BudgetStore,
    RecurringStore
)



class BudgetService:

    def __init__(self, data_dir: str = "data") -> None:
        self.repository = TransactionRepository(data_dir)
        self.category_store = CategoryStore(data_dir)
        self.budget_store = BudgetStore(data_dir)
        self.recurring_store = RecurringStore(data_dir)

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
        
        for rule in self.recurring_store.list_rules():
            if rule.category == category:
                raise ValueError(
                    "반복 거래에서 사용 중인 카테고리는 삭제할 수 없습니다."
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

        allowed_columns = {
            "date", "type", "category",
            "amount", "memo", "tags"
        }

        try:
            with open(
                file_path,
                "r",
                encoding="utf-8-sig",
                newline=""
            ) as file:

                reader = csv.DictReader(file, strict=True)

                headers = reader.fieldnames or []

                # 중복 헤더 검증
                if len(headers) != len(set(headers)):
                    raise ValueError("CSV 헤더가 중복되었습니다.")

                # 필수 헤더 검증
                missing = required_columns - set(headers)

                if missing:
                    raise ValueError(
                        f"필수 헤더 누락: {', '.join(sorted(missing))}"
                    )

                # 허용되지 않은 헤더 검증
                unknown = set(headers) - allowed_columns

                if unknown:
                    raise ValueError(
                        f"허용되지 않은 헤더: {', '.join(sorted(unknown))}"
                    )

                # 거래 데이터 처리
                for row in reader:

                    try:
                        if None in row:
                            raise ValueError(
                                "CSV 열 개수가 올바르지 않습니다."
                            )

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

                        self.validate_transaction(transaction)

                        transactions.append(transaction)

                    except ValueError:
                        skipped += 1

        except csv.Error as error:
            raise ValueError(
                f"CSV 형식 오류: {error}"
            ) from error

        # 정상 거래 일괄 저장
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
            self.budget_store.file_path,
            self.recurring_store.file_path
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

    def backup(self) -> Path:

        backup_dir = self.repository.data_dir / "backups"
        backup_dir.mkdir(parents=True, exist_ok=True)

        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S_%f")

        backup_path = backup_dir / f"budget_backup_{timestamp}.zip"

        files = [
            self.repository.file_path,
            self.category_store.file_path,
            self.budget_store.file_path,
            self.recurring_store.file_path
        ]

        temp_path = None

        try:
            with tempfile.NamedTemporaryFile(
                dir=backup_dir,
                delete=False
            ) as file:

                temp_path = Path(file.name)

            with ZipFile(
                temp_path,
                "w",
                compression=ZIP_DEFLATED
            ) as backup_file:

                for file_path in files:
                    backup_file.write(
                        file_path,
                        arcname=file_path.name
                    )

            os.replace(temp_path, backup_path)

        finally:
            if temp_path is not None:
                temp_path.unlink(missing_ok=True)

        return backup_path

        # 반복 거래 등록
    def add_recurring(
        self,
        day: int,
        transaction_type: str,
        category: str,
        amount: int,
        memo: str = "",
        tags: list[str] | None = None
    ) -> RecurringRule:

        if not 1 <= day <= 31:
            raise ValueError("거래일은 1~31 사이여야 합니다.")

        rule = RecurringRule(
            id=Transaction.generate_id(),
            day=day,
            type=transaction_type,
            category=category,
            amount=amount,
            memo=memo,
            tags=tags if tags is not None else []
        )

        # 기존 거래 검증 함수 재사용
        transaction = Transaction(
            id=rule.id,
            type=rule.type,
            date="2000-01-01",
            amount=rule.amount,
            category=rule.category,
            memo=rule.memo,
            tags=rule.tags
        )

        self.validate_transaction(transaction)
        self.recurring_store.add(rule)

        return rule

    # 반복 거래 목록
    def list_recurring(self) -> list[RecurringRule]:

        return self.recurring_store.list_rules()

    # 반복 거래 삭제
    def remove_recurring(self, rule_id: str) -> None:

        self.recurring_store.remove(rule_id)

    # 특정 월의 반복 거래 자동 생성
    def generate_recurring(
        self,
        month: str
    ) -> tuple[int, int]:

        self.validate_month(month)

        year, month_number = map(int, month.split("-"))
        last_day = monthrange(year, month_number)[1]

        rules = self.recurring_store.list_rules()

        candidates: dict[str, Transaction] = {}
        skipped = 0

        for rule in rules:

            # 31일이 없는 달은 해당 달의 마지막 날짜 사용
            day = min(rule.day, last_day)

            # 반복 규칙 ID와 월을 이용하여 고정 거래 ID 생성
            transaction_id = str(
                uuid5(
                    NAMESPACE_URL,
                    f"budget-app:{rule.id}:{month}"
                )
            )

            transaction = Transaction(
                id=transaction_id,
                type=rule.type,
                date=f"{month}-{day:02d}",
                amount=rule.amount,
                category=rule.category,
                memo=rule.memo,
                tags=rule.tags
            )

            self.validate_transaction(transaction)
            candidates[transaction_id] = transaction

        # 이미 생성된 거래는 제외
        for transaction in self.repository.iter_transactions():

            if transaction.id in candidates:
                del candidates[transaction.id]
                skipped += 1

        if candidates:
            self.repository.add_many(
                list(candidates.values())
            )

        return len(candidates), skipped