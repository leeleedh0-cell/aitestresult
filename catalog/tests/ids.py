"""ID 검사 공통 로직 — CLAUDE.md 「이름 규칙」의 ID 규칙과 매핑(notes/FEATURE_MAP.md)이 어긋나는 곳을 찾는다.

- 형식: 기능 ID F-{DOMAIN}-{NNN}, 테스트 ID T-{DOMAIN}-{NNN}-{TYPE}-{NNN}, 테스트 ID의 앞부분은 그 행의 기능 ID와 같다
- 중복: 기능 ID · 테스트 ID는 매핑 안에서 한 번만, 테스트 주석의 테스트 ID도 한 번만
- 참조: 문제 N 테스트 파일의 테스트마다 바로 위 주석에 기능 ID · 테스트 ID가 있고, 그 둘이 매핑의 같은 행 · 같은 테스트 이름과 맞는다
- 테스트 칸이 빈 행(아직 테스트를 만들기 전인 기능)은 건너뛴다
"""

import re
from pathlib import Path

APP = Path(__file__).resolve().parents[2]
MAP = APP / "notes" / "FEATURE_MAP.md"
DOMAINS = "CATALOG|PRICING|PICKUP|COMMON"
F_ID = re.compile(rf"^F-({DOMAINS})-\d{{3}}$")
T_ID = re.compile(rf"^T-({DOMAINS})-\d{{3}}-(FUNC|REG|INT|PERF)-\d{{3}}$")
ANY_ID = re.compile(r"\b[FT]-[A-Z]+-[0-9A-Z-]*[0-9]\b")
TEST_DEF = re.compile(r"^\s*def (test_\w+)\(")


def map_rows():
    """매핑의 기능 행 → [{"fid", "tests": [(테스트 ID, 테스트 이름)]}]."""
    rows = []
    for line in MAP.read_text(encoding="utf-8").splitlines():
        if not line.startswith("| F-"):
            continue
        cells = [cell.strip() for cell in line.strip().strip("|").split("|")]
        tests = []
        for part in cells[3].split(" · ") if len(cells) > 3 else []:
            if "→" in part:
                tid, name = (text.strip() for text in part.split("→", 1))
                tests.append((tid, name))
        rows.append({"fid": cells[0], "tests": tests})
    return rows


def test_files(app, problem):
    """문제 N의 테스트 파일(ID 검사 파일 자신은 뺀다)."""
    folder = APP / app / "tests"
    return [path for path in sorted(folder.glob(f"test_{problem}_*.py")) if not path.name.endswith("_ids.py")]


def comments(paths):
    """테스트마다 바로 위 주석의 ID → [(파일:줄, 테스트 이름, 기능 ID들, 테스트 ID들)]."""
    found = []
    for path in paths:
        lines = path.read_text(encoding="utf-8").splitlines()
        for number, line in enumerate(lines):
            match = TEST_DEF.match(line)
            if not match:
                continue
            above = lines[number - 1].strip() if number else ""
            ids = ANY_ID.findall(above) if above.startswith("#") else []
            found.append((f"{path.relative_to(APP).as_posix()}:{number + 1}", match.group(1),
                          [i for i in ids if i.startswith("F-")], [i for i in ids if i.startswith("T-")]))
    return found


def format_errors():
    errors = []
    for row in map_rows():
        if not F_ID.match(row["fid"]):
            errors.append(f"매핑 기능 ID 형식 오류: {row['fid']}")
        for tid, _ in row["tests"]:
            if not T_ID.match(tid):
                errors.append(f"매핑 테스트 ID 형식 오류: {tid}")
            elif not tid.startswith("T-" + row["fid"][2:] + "-"):
                errors.append(f"테스트 ID {tid}의 기능 부분이 행의 기능 ID {row['fid']}와 다르다")
    return errors


def duplicate_errors(paths):
    errors = []
    fids = [row["fid"] for row in map_rows()]
    tids = [tid for row in map_rows() for tid, _ in row["tests"]]
    noted = [tid for _, _, _, tids_above in comments(paths) for tid in tids_above]
    for label, ids in (("매핑 기능 ID", fids), ("매핑 테스트 ID", tids), ("테스트 주석의 테스트 ID", noted)):
        errors += [f"{label} 중복: {i}" for i in sorted({i for i in ids if ids.count(i) > 1})]
    return errors


def reference_errors(paths):
    """테스트 주석 ↔ 매핑이 어긋나는 곳(끊어진 참조 · 빠진 주석 · 빠진 매핑)."""
    errors = []
    by_tid = {tid: (row["fid"], name) for row in map_rows() for tid, name in row["tests"]}
    by_name = {name: tid for tid, (_, name) in by_tid.items()}
    seen_names = set()
    for where, name, fids, tids in comments(paths):
        seen_names.add(name)
        if len(fids) != 1 or len(tids) != 1:
            errors.append(f"{where} {name}: 바로 위 주석에 기능 ID · 테스트 ID가 하나씩 있어야 한다")
            continue
        fid, tid = fids[0], tids[0]
        if tid not in by_tid:
            errors.append(f"{where} {name}: {tid}가 매핑에 없다")
        elif by_tid[tid] != (fid, name):
            errors.append(f"{where} {name}: 주석 {fid} · {tid} ≠ 매핑 {by_tid[tid][0]} · {by_tid[tid][1]}")
    for name, tid in by_name.items():
        if name in seen_names:
            continue
        if any(name in path.read_text(encoding="utf-8") for path in paths):
            errors.append(f"매핑의 {tid} → {name}: 테스트 위 주석에서 찾지 못했다")
    return errors
