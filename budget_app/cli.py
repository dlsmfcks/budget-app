import argparse
import sys

from .service import BudgetService
from .decorators import handle_errors, log_execution
from .formatters import print_transactions


def handle_add(service: BudgetService) -> None:

    transaction_date = input("날짜(YYYY-MM-DD): ").strip()
    transaction_type = input("타입(income/expense): ").strip()

    categories = service.category_store.get_categories()
    print("등록된 카테고리:", ", ".join(categories))

    category = input("카테고리: ").strip()

    try:
        amount = int(input("금액(양수): "))
    except ValueError:
        raise ValueError("금액은 정수로 입력해야 합니다.")

    memo = input("메모(선택): ").strip()
    tags_input = input("태그(쉼표 구분, 선택): ").strip()

    tags = [
        tag.strip()
        for tag in tags_input.split(",")
        if tag.strip()
    ]

    transaction = service.add_transaction(
        transaction_date,
        transaction_type,
        category,
        amount,
        memo,
        tags
    )

    print(f"[저장 완료] id={transaction.id}")


def handle_list(
    service: BudgetService,
    limit: int
) -> None:

    print_transactions(
        service.list_transactions(limit),
        "[안내] 등록된 거래가 없습니다."
    )

def handle_category(
    service: BudgetService,
    command: str
) -> None:
    if command == "add":
        category = input("카테고리명: ").strip()
        service.add_category(category)
        print(f"[저장 완료] category={category}")
    elif command == "list":
        for category in service.list_categories():
            print(f"- {category}")
    elif command == "remove":
        category = input("삭제할 카테고리명: ").strip()
        service.remove_category(category)
        print(f"[삭제 완료] category={category}")


def handle_update(
    service: BudgetService,
    args: argparse.Namespace
) -> None:

    if all(value is None for value in (
        args.date,
        args.type,
        args.category,
        args.amount,
        args.memo,
        args.tags
    )):
        raise ValueError("수정할 항목을 하나 이상 입력하세요.")

    tags = None

    if args.tags is not None:
        tags = [
            tag.strip()
            for tag in args.tags.split(",")
            if tag.strip()
        ]

    transaction = service.update_transaction(
        transaction_id=args.id,
        transaction_date=args.date,
        transaction_type=args.type,
        category=args.category,
        amount=args.amount,
        memo=args.memo,
        tags=tags
    )

    print(f"[수정 완료] id={transaction.id}")


def handle_delete(
    service: BudgetService,
    transaction_id: str
) -> None:

    service.delete_transaction(transaction_id)

    print(f"[삭제 완료] id={transaction_id}")

def handle_search(
    service: BudgetService,
    args: argparse.Namespace
) -> None:

    transactions = service.search_transactions(
        start_date=args.start_date,
        end_date=args.end_date,
        category=args.category,
        transaction_type=args.type,
        keyword=args.q,
        tag=args.tag
    )

    print_transactions(
        transactions,
        "[안내] 검색 조건에 해당하는 거래가 없습니다."
    )
    # 월별 요약 명령어 처리
def handle_summary(
    service: BudgetService,
    month: str,
    top: int
) -> None:

    summary = service.summarize(month, top)

    print(f"\n{month} 월별 요약")

    if summary.transaction_count == 0:
        print("[안내] 해당 월의 거래 데이터가 없습니다.")

    print(f"총수입: {summary.total_income:,}원")
    print(f"총지출: {summary.total_expense:,}원")
    print(f"잔액: {summary.balance:,}원")

    # 예산이 설정된 경우
    if summary.budget is not None:

        usage = (
            summary.total_expense / summary.budget
        ) * 100

        print(f"\n예산: {summary.budget:,}원")
        print(f"예산 사용률: {usage:.1f}%")

        if summary.total_expense > summary.budget:

            excess = (
                summary.total_expense - summary.budget
            )

            print(f"[경고] 예산을 {excess:,}원 초과했습니다.")

    else:
        print("\n[안내] 설정된 예산이 없습니다.")

    # 카테고리별 지출 순위
    print(f"\n지출 TOP {top}")

    if not summary.top_categories:
        print("지출 내역 없음")

    for rank, (category, amount) in enumerate(
        summary.top_categories,
        start=1
    ):
        print(f"{rank}) {category} {amount:,}원")


def handle_budget(
    service: BudgetService,
    args: argparse.Namespace
) -> None:

    if args.budget_command == "set":

        service.set_budget(args.month, args.amount)

        print(
            f"[저장 완료] {args.month} "
            f"예산 {args.amount:,}원"
        )

    elif args.budget_command == "get":

        budget = service.get_budget(args.month)

        if budget is None:
            print("[안내] 설정된 예산이 없습니다.")
        else:
            print(f"{args.month} 예산: {budget:,}원")

def handle_import(
    service: BudgetService,
    file_path: str
) -> None:

    imported, skipped = service.import_csv(file_path)

    print(
        f"[완료] imported={imported}, "
        f"skipped={skipped}"
    )


def handle_export(
    service: BudgetService,
    args: argparse.Namespace
) -> None:

    count = service.export_csv(
        file_path=args.out,
        month=args.month,
        start_date=args.start_date,
        end_date=args.end_date
    )

    print(f"[완료] {args.out} ({count} records)")


class CLIArgumentParser(argparse.ArgumentParser):

    def error(self, message: str) -> None:
        self.print_usage(sys.stderr)

        print(f"[오류] {message}", file=sys.stderr)
        print(
            "[힌트] -help 옵션으로 사용 방법을 확인하세요.",
            file=sys.stderr
        )

        raise SystemExit(2)

# 백업 명령어 처리
def handle_backup(service: BudgetService) -> None:
    backup_path = service.backup()

    print(f"[백업 완료] {backup_path}")

# 반복 거래 명령어 처리
def handle_recurring(
    service: BudgetService,
    args: argparse.Namespace
) -> None:

    if args.recurring_command == "add":

        day = int(input("매월 거래일(1~31): "))

        transaction_type = input(
            "타입(income/expense): "
        ).strip()

        print(
            "등록된 카테고리:",
            ", ".join(service.list_categories())
        )

        category = input("카테고리: ").strip()
        amount = int(input("금액(양수): "))
        memo = input("메모(선택): ").strip()

        tags = [
            tag.strip()
            for tag in input("태그(쉼표 구분, 선택): ").split(",")
            if tag.strip()
        ]

        rule = service.add_recurring(
            day,
            transaction_type,
            category,
            amount,
            memo,
            tags
        )

        print(f"[저장 완료] recurring_id={rule.id}")

    elif args.recurring_command == "list":

        rules = service.list_recurring()

        if not rules:
            print("[안내] 등록된 반복 거래가 없습니다.")

        for rule in rules:

            print(
                f"{rule.id} | "
                f"매월 {rule.day}일 | "
                f"{rule.type} | "
                f"{rule.category} | "
                f"{rule.amount:,}원 | "
                f"{rule.memo}"
            )

    elif args.recurring_command == "generate":

        generated, skipped = service.generate_recurring(
            args.month
        )

        print(
            f"[완료] generated={generated}, "
            f"skipped={skipped}"
        )

    elif args.recurring_command == "remove":

        service.remove_recurring(args.id)

        print(f"[삭제 완료] recurring_id={args.id}")


@log_execution
@handle_errors
def main() -> int:

    parser = CLIArgumentParser(
        description="콘솔 가계부 프로그램"
    )

    parser.add_argument("-help", action="help")

    parser.add_argument(
        "-data-dir", "--data-dir",
        default="data",
        help="데이터 저장 폴더"
    )

    subparsers = parser.add_subparsers(
        dest="command",
        required=True
    )

    # add
    add_parser = subparsers.add_parser(
        "add", help="거래 추가"
    )
    add_parser.add_argument("-help", action="help")

    # list
    list_parser = subparsers.add_parser(
        "list", help="거래 목록 조회"
    )
    list_parser.add_argument("-help", action="help")
    list_parser.add_argument(
        "-limit", "--limit", type=int, default=10
    )

    # category
    category_parser = subparsers.add_parser(
        "category", help="카테고리 관리"
    )
    category_parser.add_argument("-help", action="help")

    category_subparsers = category_parser.add_subparsers(
        dest="category_command",
        required=True
    )

    for command in ("add", "list", "remove"):
        command_parser = category_subparsers.add_parser(command)
        command_parser.add_argument("-help", action="help")

    # update
    update_parser = subparsers.add_parser(
        "update", help="거래 수정"
    )
    update_parser.add_argument("-help", action="help")
    update_parser.add_argument("-id", "--id", required=True)
    update_parser.add_argument("-date", "--date")
    update_parser.add_argument("-type", "--type")
    update_parser.add_argument("-category", "--category")
    update_parser.add_argument("-amount", "--amount", type=int)
    update_parser.add_argument("-memo", "--memo")
    update_parser.add_argument("-tags", "--tags")

    # delete
    delete_parser = subparsers.add_parser(
        "delete", help="거래 삭제"
    )
    delete_parser.add_argument("-help", action="help")
    delete_parser.add_argument("-id", "--id", required=True)

    # search
    search_parser = subparsers.add_parser(
        "search", help="거래 검색"
    )
    search_parser.add_argument("-help", action="help")
    search_parser.add_argument("-from", "--from", dest="start_date")
    search_parser.add_argument("-to", "--to", dest="end_date")
    search_parser.add_argument("-category", "--category")
    search_parser.add_argument("-type", "--type")
    search_parser.add_argument("-q", "--q")
    search_parser.add_argument("-tag", "--tag")

    # summary
    summary_parser = subparsers.add_parser(
        "summary", help="월별 거래 요약"
    )
    summary_parser.add_argument("-help", action="help")
    summary_parser.add_argument("-month", "--month", required=True)
    summary_parser.add_argument("-top", "--top", type=int, default=3)

    # budget
    budget_parser = subparsers.add_parser(
        "budget", help="월별 예산 관리"
    )
    budget_parser.add_argument("-help", action="help")

    budget_subparsers = budget_parser.add_subparsers(
        dest="budget_command",
        required=True
    )

    budget_set = budget_subparsers.add_parser("set")
    budget_set.add_argument("-help", action="help")
    budget_set.add_argument("-month", "--month", required=True)
    budget_set.add_argument("-amount", "--amount", type=int, required=True)

    budget_get = budget_subparsers.add_parser("get")
    budget_get.add_argument("-help", action="help")
    budget_get.add_argument("-month", "--month", required=True)

    # import
    import_parser = subparsers.add_parser(
        "import", help="CSV 거래 가져오기"
    )
    import_parser.add_argument("-help", action="help")
    import_parser.add_argument(
        "-from", "--from", dest="file_path", required=True
    )

    # export
    export_parser = subparsers.add_parser(
        "export", help="CSV 거래 내보내기"
    )
    export_parser.add_argument("-help", action="help")
    export_parser.add_argument("-out", "--out", required=True)
    export_parser.add_argument("-month", "--month")
    export_parser.add_argument("-from", "--from", dest="start_date")
    export_parser.add_argument("-to", "--to", dest="end_date")

    backup_parser = subparsers.add_parser(
        "backup",
        help="가계부 데이터 백업"
    )

    backup_parser.add_argument("-help", action="help")

        # recurring 명령어
    recurring_parser = subparsers.add_parser(
        "recurring",
        help="반복 거래 관리"
    )

    recurring_parser.add_argument("-help", action="help")

    recurring_subparsers = recurring_parser.add_subparsers(
        dest="recurring_command",
        required=True
    )

    for command in ("add", "list", "generate", "remove"):

        command_parser = recurring_subparsers.add_parser(command)
        command_parser.add_argument("-help", action="help")

        if command == "generate":
            command_parser.add_argument(
                "-month", "--month", required=True
            )

        elif command == "remove":
            command_parser.add_argument(
                "-id", "--id", required=True
            )

    # 사용자 명령어 분석
    args = parser.parse_args()

    # 서비스 객체 생성
    service = BudgetService(args.data_dir)

    # 명령어에 따른 기능 실행
    if args.command == "add":
        handle_add(service)

    elif args.command == "list":
        handle_list(service, args.limit)

    elif args.command == "category":
        handle_category(service, args.category_command)

    elif args.command == "update":
        handle_update(service, args)

    elif args.command == "delete":
        handle_delete(service, args.id)

    elif args.command == "search":
        handle_search(service, args)

    elif args.command == "summary":
        handle_summary(service, args.month, args.top)

    elif args.command == "budget":
        handle_budget(service, args)

    elif args.command == "import":
        handle_import(service, args.file_path)

    elif args.command == "export":
        handle_export(service, args)

    elif args.command == "backup":
        handle_backup(service)

    elif args.command == "recurring":
        handle_recurring(service, args)

    return 0