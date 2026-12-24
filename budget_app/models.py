from dataclasses import dataclass, field, asdict
from uuid import uuid4


@dataclass
class Transaction:
        id: str
        type: str
        date: str
        amount: int
        category: str

        memo: str = ""
        tags: list[str] = field(default_factory=list)

        def to_dict(self) -> dict:
            return asdict(self)

        @classmethod
        def from_dict(cls, data: dict) -> "Transcation":
            return cls(**data)

        @staticmethod
        def generate_id() -> str:
            return str(uuid4())

@dataclass
class MonthlySummary:
    month: str
    total_income: int
    total_expense: int
    balance: int
    transaction_count: int
    top_categories: list[tuple[str, int]]
    budget: int | None = None