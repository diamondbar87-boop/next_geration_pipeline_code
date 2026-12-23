"""기능 · 테스트 ID 검사의 공통 로직 (test_2_ids.py · test_3_ids.py가 쓴다).

ID 형식 · 중복, 매핑(notes/FEATURE_MAP.md) · 테스트 위 주석 · 체크리스트(notes/keep-N.md)가 어긋나는 곳을 잡는다.
테스트 칸이 빈 행(아직 테스트를 만들기 전인 기능)은 건너뛴다.
"""

import re
from pathlib import Path

APP = Path(__file__).resolve().parents[2]
DOMAINS = "CATALOG|PRICING|PICKUP|COMMON"
TYPES = "FUNC|REG|INT|PERF"
FEATURE_ID = re.compile(rf"F-(?:{DOMAINS})-\d{{3}}")
TEST_ID = re.compile(rf"T-(?:{DOMAINS})-\d{{3}}-(?:{TYPES})-\d{{3}}")
LOOSE_ID = re.compile(r"\b[FT]-[A-Z]+-\d+(?:-[A-Z]+-\d+)?\b")  # 형식이 틀린 ID도 찾는다
TEST_ITEM = re.compile(r"(T-[A-Z]+-\d+-[A-Z]+-\d+)\s*→\s*(test_\w+)")


def map_rows():
    """매핑 표의 행: {"id", "code", "tests": [(테스트 ID, 이름)], "tests_text", "problem": 문제 번호(첫 숫자)}"""
    rows = []
    for line in (APP / "notes" / "FEATURE_MAP.md").read_text(encoding="utf-8").splitlines():
        if not line.startswith("| F-"):
            continue
        cells = [cell.strip() for cell in line.strip().strip("|").split("|")]
        problem = re.match(r"\d+", cells[4]) if len(cells) > 4 else None
        rows.append({"id": cells[0], "code": cells[2], "tests_text": cells[3], "tests": TEST_ITEM.findall(cells[3]),
                     "problem": int(problem.group()) if problem else None})
    return rows


def test_files(problem):
    return sorted(path for path in APP.glob(f"*/tests/test_{problem}_*.py") if not path.name.endswith("_ids.py"))


def test_comments(problem):
    """테스트 파일의 {테스트 이름: (기능 ID 목록, 테스트 ID 목록 또는 None)}. 테스트 바로 위 주석 줄에서 읽는다."""
    found = {}
    for path in test_files(problem):
        previous = []
        for line in path.read_text(encoding="utf-8").splitlines():
            stripped = line.strip()
            match = re.match(r"def (test_\w+)\(", stripped)
            if match:
                comment = next((text for text in reversed(previous) if text.startswith("#")), "")
                found[match.group(1)] = (LOOSE_ID.findall(comment), comment)
            if stripped and not stripped.startswith("@"):
                previous = [stripped]
            elif stripped:
                previous.append(stripped)
    return found


def check_format_and_unique():
    errors, features, tests = [], set(), set()
    for row in map_rows():
        if not FEATURE_ID.fullmatch(row["id"]):
            errors.append(f"기능 ID 형식이 틀리다: {row['id']}")
        if row["id"] in features:
            errors.append(f"기능 ID가 겹친다: {row['id']}")
        features.add(row["id"])
        if row["tests_text"] and not row["tests"]:
            errors.append(f"{row['id']}: 테스트 칸을 「테스트 ID → 이름」으로 읽지 못했다")
        for test_id, name in row["tests"]:
            if not TEST_ID.fullmatch(test_id):
                errors.append(f"테스트 ID 형식이 틀리다: {test_id}")
            if test_id in tests:
                errors.append(f"테스트 ID가 겹친다: {test_id}")
            tests.add(test_id)
            if test_id[2:].split("-")[:2] != row["id"][2:].split("-")[:2]:
                errors.append(f"{test_id}는 {row['id']}의 테스트가 아니다(도메인 · 번호가 다르다)")
    return errors


def check_map_vs_tests(problem):
    """매핑의 테스트 칸 ↔ test_N_*.py의 함수와 주석. 문제 1 테스트는 주석 없이 이름만 본다(이름 규칙 6)."""
    errors = []
    rows = [row for row in map_rows() if row["problem"] == problem and row["tests"]]
    defined = test_comments(problem)
    mapped = {}
    for row in rows:
        for test_id, name in row["tests"]:
            mapped[name] = (row["id"], test_id)
            if name not in defined:
                errors.append(f"{row['id']}: 매핑의 테스트 {name}이(가) test_{problem}_*.py에 없다")
    if problem >= 2 and rows:
        for name, (ids, comment) in defined.items():
            if name not in mapped:
                errors.append(f"{name}: 매핑의 테스트 칸에 없다")
                continue
            feature_id, test_id = mapped[name]
            if not comment:
                errors.append(f"{name}: 위 주석(「# 기능: … · {feature_id} · {test_id}」)이 없다")
            elif feature_id not in ids or test_id not in ids:
                errors.append(f"{name}: 주석의 ID({', '.join(ids) or '없음'})가 매핑({feature_id} · {test_id})과 다르다")
    return errors


def check_checklist(problem):
    """notes/keep-N.md 줄 앞의 기능 ID가 매핑에 있고, 그 문제의 기능인지."""
    errors, rows = [], {row["id"]: row for row in map_rows()}
    for line in (APP / "notes" / f"keep-{problem}.md").read_text(encoding="utf-8").splitlines():
        if not re.match(r"- (?:★ )?[FT]-", line):  # 기능 줄만 본다(설명 줄의 예시 ID는 건너뛴다)
            continue
        for item in LOOSE_ID.findall(line):
            if item not in rows:
                errors.append(f"체크리스트의 {item}이(가) 매핑에 없다")
            elif rows[item]["problem"] != problem:
                errors.append(f"체크리스트의 {item}은(는) 문제 {rows[item]['problem']}의 기능이다")
    return errors
