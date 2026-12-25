# Codyssey - 콘솔 가계부 서비스

## 1. 프로젝트 소개

Python을 활용하여 터미널에서 수입과 지출을 관리할 수 있는
파일 기반 가계부 프로그램을 구현하였다.

거래 추가, 조회, 수정, 삭제뿐만 아니라 조건별 검색, 월별 요약,
예산 관리, 카테고리 관리, CSV 가져오기 및 내보내기 기능을 제공한다.

데이터는 JSONL 파일로 저장하며, 제너레이터, 데코레이터,
타입 힌트 및 모듈 분리를 적용하였다.

## 2. 개발 환경

- Python 3.10 이상
- WSL Ubuntu
- Visual Studio Code
- Git
- Python 표준 라이브러리 사용

별도의 외부 라이브러리 설치는 필요하지 않다.

## 3. 프로젝트 구조

```text
budget-app/
├── budget_app/
│   ├── __init__.py
│   ├── __main__.py
│   ├── cli.py
│   ├── models.py
│   ├── repository.py
│   ├── service.py
│   └── decorators.py
├── data/
│   ├── transactions.jsonl
│   ├── categories.jsonl
│   └── budgets.jsonl
├── .gitignore
└── README.md
```

| 파일 | 역할 |
| --- | --- |
| __main__.py | 프로그램 실행 시작점 |
| cli.py | 명령어 분석 및 사용자 입력 처리 |
| models.py | 거래 및 월별 요약 데이터 모델 정의 |
| repository.py | JSONL 파일 저장 및 조회 |
| service.py | 입력 검증 및 핵심 기능 처리 |
| decorators.py | 공통 예외 처리 |

## 4. 실행 방법

프로젝트 최상위 폴더에서 실행한다.

```bash
python3 -m budget_app -help
```

각 명령어의 사용 방법도 확인할 수 있다.

```bash
python3 -m budget_app add -help
python3 -m budget_app search -help
```

## 5. 주요 기능 및 명령어

### 거래 추가

```bash
python3 -m budget_app add
```

날짜, 타입, 카테고리, 금액, 메모, 태그를 대화형으로 입력한다.
거래 등록이 완료되면 고유 UUID가 출력된다.

### 거래 조회

```bash
python3 -m budget_app list -limit 5
```

거래 날짜 기준 최신순으로 출력하며 기본 조회 개수는 10개이다.

### 거래 검색

```bash
python3 -m budget_app search -category food
python3 -m budget_app search -type expense
python3 -m budget_app search -from 2026-12-01 -to 2026-12-31
python3 -m budget_app search -q "점심"
python3 -m budget_app search -tag meal
```

여러 조건을 함께 입력하면 모든 조건을 만족하는 거래를 검색한다.

### 거래 수정

거래 수정은 옵션 입력 방식으로 구현하였다.

```bash
python3 -m budget_app update -id 거래ID -amount 20000 -memo "저녁"
```

입력한 항목만 수정하며 나머지 데이터와 거래 ID는 유지한다.

수정 가능한 옵션:
-date, -type, -category, -amount, -memo, -tags

### 거래 삭제

```bash
python3 -m budget_app delete -id 거래ID
```

존재하지 않는 거래 ID를 입력하면 오류가 출력된다.

### 카테고리 관리

```bash
python3 -m budget_app category add
python3 -m budget_app category list
python3 -m budget_app category remove
```

이미 등록된 카테고리의 중복 추가를 방지하며,
거래에서 사용 중인 카테고리는 삭제할 수 없다.

### 월별 요약

```bash
python3 -m budget_app summary -month 2026-12 -top 3
```

총수입, 총지출, 잔액 및 카테고리별 지출 순위를 출력한다.

### 예산 관리

```bash
python3 -m budget_app budget set -month 2026-12 -amount 50000
python3 -m budget_app budget get -month 2026-12
```

월별 예산을 저장하며 summary 실행 시 예산 사용률과
예산 초과 여부를 출력한다.

### CSV 가져오기

```bash
python3 -m budget_app import -from import.csv
```

CSV의 거래 데이터를 검증한 후 정상 거래를 일괄 저장한다.

유효하지 않은 거래는 제외하고 가져온 건수와 제외된 건수를 출력한다.

### CSV 내보내기

```bash
python3 -m budget_app export -out export.csv -month 2026-12
```

또는 날짜 범위를 지정할 수 있다.

```bash
python3 -m budget_app export -out export.csv -from 2026-12-01 -to 2026-12-31
```

월 또는 날짜 범위는 반드시 지정해야 한다.

기본 옵션 표기는 단일 하이픈(-)을 사용하며,
일부 옵션은 이중 하이픈(--)도 지원한다.

## 6. 데이터 저장 방식

저장 형식은 JSONL을 사용한다.
JSONL은 한 줄에 하나의 JSON 객체를 저장하는 형식이다.

| 파일 | 저장 내용 |
| --- | --- |
| transactions.jsonl | 수입 및 지출 거래 내역 |
| categories.jsonl | 카테고리 목록 |
| budgets.jsonl | 월별 예산 |

기본 저장 경로는 ./data이며 최초 실행 시 자동 생성한다.

카테고리 파일이 없거나 비어 있으면 food, transport, rent,
salary, shopping, other를 기본 카테고리로 생성한다.

저장 폴더는 다음과 같이 변경할 수 있다.

```bash
python3 -m budget_app -data-dir test_data list
```

### 거래 데이터 예시

```json
{"id":"거래 UUID","type":"expense","date":"2026-12-23","amount":15000,"category":"food","memo":"점심","tags":["meal"]}
```

## 7. CSV 스키마

CSV 파일은 UTF-8 인코딩과 헤더를 사용한다.

| Column | 필수 여부 | 설명 |
| --- | --- | --- |
| date | Y | YYYY-MM-DD 형식 |
| type | Y | income 또는 expense |
| category | Y | 등록된 카테고리 |
| amount | Y | 양수 정수 |
| memo | N | 거래 메모 |
| tags | N | 쉼표 구분 문자열 |

CSV 파일 예시:

```csv
date,type,category,amount,memo,tags
2026-12-20,income,salary,500000,월급,salary
2026-12-21,expense,transport,1500,버스,traffic
2026-12-23,expense,food,15000,점심,"meal,lunch"
```

여러 태그를 입력하는 경우 CSV 형식에 맞게 큰따옴표로 감싼다.

## 8. 주요 구현 기술

### 제너레이터

repository.py의 iter_transactions() 함수에서 yield를 사용하여
거래 데이터를 한 줄씩 읽도록 구현하였다.

목록 조회, 검색, 월별 요약에서 해당 함수를 재사용하여
기존 거래 전체를 메모리에 저장하지 않고 처리한다.

거래 파일은 저장 시 날짜 기준 최신순을 유지하므로
조회 시 전체 거래를 다시 정렬할 필요가 없다.

### 데코레이터

decorators.py의 handle_errors()를 main() 함수에 적용하였다.

공통 예외 처리 기능을 CLI의 핵심 기능과 분리하여
오류 발생 시 스택트레이스 대신 원인과 해결 힌트를 출력한다.

### 타입 힌트 및 데이터 클래스

Transaction 및 MonthlySummary를 dataclass로 정의하였다.

함수의 매개변수와 반환 타입에 타입 힌트를 적용하여
데이터의 구조와 함수의 입출력 계약을 명확하게 표현하였다.

### 안전한 파일 저장

거래 수정 및 삭제 시 기존 파일을 직접 수정하지 않고
임시 파일에 데이터를 작성한 후 os.replace()로 교체한다.

이를 통해 새로운 파일 작성에 실패했을 때 기존 파일이
불완전한 데이터로 덮어써지는 문제를 방지한다.

## 9. 입력 검증 및 예외 처리

다음과 같은 잘못된 요청을 검증한다.

- 잘못된 날짜 및 월 형식
- 음수 또는 0인 금액
- 허용되지 않은 거래 타입
- 등록되지 않은 카테고리
- 중복 카테고리 등록
- 사용 중인 카테고리 삭제
- 존재하지 않는 거래 ID
- 잘못된 검색 기간
- 존재하지 않는 CSV 파일
- 잘못된 명령어 옵션

프로그램 종료 코드는 다음과 같다.

| 종료 코드 | 설명 |
| --- | --- |
| 0 | 정상 종료 |
| 1 | 프로그램 실행 오류 |
| 2 | 명령어 또는 옵션 입력 오류 |

## 10. 테스트 결과

| 테스트 항목 | 결과 |
| --- | --- |
| 거래 추가 및 조회 | 성공 |
| 거래 수정 및 삭제 | 성공 |
| 조건별 거래 검색 | 성공 |
| 카테고리 추가 및 삭제 | 성공 |
| 사용 중인 카테고리 삭제 방지 | 성공 |
| 월별 요약 | 성공 |
| 예산 설정 및 조회 | 성공 |
| 예산 초과 경고 | 성공 |
| CSV 가져오기 및 내보내기 | 성공 |
| 잘못된 입력 처리 | 성공 |
| 저장 파일 자동 생성 | 성공 |
| 저장 경로 변경 | 성공 |
| 오류 종료 코드 확인 | 성공 |
| Python 문법 검사 | 성공 |

문법 검사 명령어:

```bash
python3 -m compileall -q budget_app
```

## 11. 한계 및 개선 방향

현재 파일 기반 저장 방식은 단일 프로그램 실행을 기준으로 한다.
여러 프로세스가 동시에 데이터를 수정하는 상황은 고려하지 않았다.

CSV 가져오기 시 새로운 거래 데이터를 메모리에 보관하여
정렬하고 기존 거래와 병합한다.

동일한 CSV를 반복해서 가져오면 거래가 중복 등록될 수 있으므로,
향후 중복 거래 검증 및 백업 기능을 추가할 수 있다.

## 12. 보너스 과제

### 백업 기능

```bash
python3 -m budget_app backup
```

data/backups 폴더에 타임스탬프가 포함된 ZIP 백업 파일을 생성한다.

백업 대상은 다음과 같다.

- transactions.jsonl
- categories.jsonl
- budgets.jsonl
- recurring.jsonl

### 반복 내역 기능

월급, 월세 등 매월 반복되는 거래를 등록하고,
특정 월의 거래 내역을 자동 생성할 수 있도록 구현하였다.

```bash
python3 -m budget_app recurring add
python3 -m budget_app recurring list
python3 -m budget_app recurring generate -month 2027-01
python3 -m budget_app recurring remove -id 반복거래ID
```

UUID5를 사용하여 반복 거래 규칙과 월을 기반으로
고정된 거래 ID를 생성한다.

동일한 월의 거래를 반복 생성하더라도 기존 거래가 존재하면
중복으로 등록되지 않는다.

해당 월에 지정한 날짜가 존재하지 않으면 말일로 처리한다.

### 출력 포맷 테이블 정렬

formatters.py에서 거래 목록과 검색 결과의 출력 기능을 분리하였다.

Python 표준 라이브러리 unicodedata를 활용하여
한글 및 영문자의 표시 너비를 계산하고,
각 열의 문자열과 금액을 정렬하였다.

기존 제너레이터 기반 스트리밍 처리 방식은 유지하였다.

### 저장 원자성 강화

storage.py의 atomic_write_jsonl() 함수를 구현하여
거래, 카테고리, 예산, 반복 거래의 파일 저장 기능을 공통화하였다.

임시 파일 작성, flush(), fsync(), os.replace() 순서로
데이터를 저장하며 오류 발생 시 임시 파일을 정리한다.

존재하지 않는 거래 ID의 삭제를 요청한 후,
기존 거래 파일의 SHA-256 해시값을 비교하여
데이터가 변경되지 않았음을 확인하였다.

단, 여러 프로세스의 동시 수정까지 지원하지는 않는다.

## 13. 보너스 기능 테스트 결과

| 테스트 항목 | 결과 |
| --- | --- |
| 타임스탬프 기반 ZIP 백업 | 성공 |
| 백업 파일 내부 데이터 확인 | 성공 |
| 반복 거래 등록 및 조회 | 성공 |
| 특정 월 반복 거래 자동 생성 | 성공 |
| 반복 거래 중복 생성 방지 | 성공 |
| 거래 목록 테이블 정렬 | 성공 |
| 검색 결과 테이블 정렬 | 성공 |
| 오류 발생 시 기존 파일 보존 | 성공 |
| 최종 Python 문법 검사 | 성공 |