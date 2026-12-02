#!/usr/bin/env python3
"""위키 건강검진 — 축 1(고아) / 2(깨진 링크) / 4(stale) / 5(schema) 기계 검사.

축 3(log 모순)은 ADR 본문의 status 와 decisions.md 요약이 의미상 어긋났는지를 봐야 하므로
문자열 비교로 판정할 수 없다. LLM 이 SKILL.md 의 Step 2 에서 직접 확인한다.

경로 지정: --vault <path> 또는 $VAULT_ROOT. 둘 다 없으면 exit 2.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
import unicodedata
from datetime import date, datetime
from pathlib import Path

# --- 규약 상수 -------------------------------------------------------------

VALID_TYPES = {"concept", "tool", "pattern", "insight", "project", "trend", "runbook"}
REQUIRED_KEYS = ["type", "tags", "source", "created", "updated"]
HARD_REQUIRED_KEYS = {"type", "created", "updated"}  # 없으면 S, 나머지는 W

STALE_DAYS = 180
RUNBOOK_STALE_DAYS = 90
ORPHAN_INFO_DAYS = 7
ORPHAN_WARN_DAYS = 30

# 오래돼도 유효한 성격의 태그 (stale 완화)
TIMELESS_TAGS = {"원칙", "멘탈모델", "principle", "mental-model"}

# 검사에서 제외하는 vault 루트 하위 디렉토리
EXCLUDED_TOP_DIRS = {"sources", "log", ".git", ".obsidian", ".trash"}

# 진입점 파일 — 링크 허브라서 고아/스키마/중복 검사 대상이 아니다
ENTRY_POINT_STEMS = {"_MOC", "_INDEX", "_README", "CLAUDE"}

# --- 정규식 ----------------------------------------------------------------

# [[대상]] / [[대상#앵커]] / [[대상|별칭]] / ![[대상]]
LINK_RE = re.compile(r"!?\[\[([^\]\|#]+?)(?:#[^\]\|]*)?(?:\|[^\]]*)?\]\]")
FENCE_RE = re.compile(r"^\s*(```|~~~)")
INLINE_CODE_RE = re.compile(r"``[^`]*``|`[^`\n]*`")
FRONTMATTER_RE = re.compile(r"\A---\s*\n(.*?)\n---\s*(?:\n|\Z)", re.DOTALL)
TAKEAWAY_RE = re.compile(r">\s*\[!important\]\s*핵심\s*Takeaway", re.IGNORECASE)
RELATED_RE = re.compile(r"^#{1,6}\s*관련\s*페이지", re.MULTILINE)
DATE_RE = re.compile(r"(\d{4})-(\d{2})-(\d{2})")


def fail(message: str, code: int = 2) -> None:
    print(message, file=sys.stderr)
    sys.exit(code)


# --- 유틸 ------------------------------------------------------------------


def levenshtein(a: str, b: str) -> int:
    """편집 거리. 외부 의존성 없이 직접 구현한다 (플러그인에 pip 설치를 요구하지 않기 위해)."""
    if a == b:
        return 0
    if not a:
        return len(b)
    if not b:
        return len(a)

    previous = list(range(len(b) + 1))
    for i, ca in enumerate(a, 1):
        current = [i]
        for j, cb in enumerate(b, 1):
            current.append(
                min(
                    previous[j] + 1,        # 삭제
                    current[j - 1] + 1,     # 삽입
                    previous[j - 1] + (ca != cb),  # 치환
                )
            )
        previous = current
    return previous[-1]


def strip_code_blocks(text: str) -> str:
    """펜스 코드 블록과 인라인 코드를 제거한다.

    문법을 설명하는 산문(예: `[[파일명]]` 으로 링크를 건다)이 깨진 링크로 오탐되는 것을 막는다.
    인라인 코드까지 지우지 않으면 규약 문서 자체가 매번 S 로 잡힌다.
    """
    out, in_fence = [], False
    for line in text.splitlines():
        if FENCE_RE.match(line):
            in_fence = not in_fence
            out.append("")
            continue
        out.append("" if in_fence else INLINE_CODE_RE.sub("", line))
    return "\n".join(out)


def parse_frontmatter(text: str) -> dict | None:
    """최소 YAML 파싱. key: value 와 [a, b] 리스트만 다룬다 (PyYAML 의존을 피한다)."""
    match = FRONTMATTER_RE.match(text)
    if not match:
        return None

    data: dict = {}
    for line in match.group(1).splitlines():
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        if ":" not in line or line.startswith((" ", "\t", "-")):
            continue
        key, _, raw = line.partition(":")
        value = raw.strip().strip('"').strip("'")
        key = key.strip()
        if value.startswith("[") and value.endswith("]"):
            items = [v.strip().strip('"').strip("'") for v in value[1:-1].split(",")]
            data[key] = [v for v in items if v]
        else:
            data[key] = value
    return data


def relpath(path: Path, vault: Path) -> str:
    """리포트용 상대경로. 플랫폼과 무관하게 항상 '/' 로 표기한다."""
    return str(path.relative_to(vault)).replace(os.sep, "/")


def parse_date(value) -> date | None:
    if not isinstance(value, str):
        return None
    match = DATE_RE.search(value)
    if not match:
        return None
    try:
        return datetime.strptime(match.group(0), "%Y-%m-%d").date()
    except ValueError:
        return None


# --- 수집 ------------------------------------------------------------------


def excluded_dirs() -> set:
    extra = os.environ.get("EXTRA_EXCLUDE_DIRS", "")
    names = set(EXCLUDED_TOP_DIRS)
    names.update(n.strip().strip("/") for n in extra.split(",") if n.strip())
    return names


def collect_files(vault: Path, skip: set):
    """(검사 대상 페이지, 링크 스캔 대상 파일) 을 모은다.

    - 페이지: wiki/ 아래 일반 문서. schema/stale/고아/중복 검사 대상.
    - 링크 스캔: 페이지 + log/ + 진입점. sources/ 는 불변이라 손댈 수 없으므로 제외한다.
    - 링크 대상 전용: sources/ (전역·프로젝트) 원본과 .md 가 아닌 첨부(pdf·png·json 등).
      검사하지 않지만 [[원본]] · [[첨부.pdf]] 링크가 풀리도록 인덱스에 넣는다.
    """
    pages, link_sources, link_targets = [], [], []

    for path in sorted(vault.rglob("*.md")):
        try:
            rel = path.relative_to(vault)
        except ValueError:
            continue
        parts = rel.parts
        if any(part in skip for part in parts[:-1]) or parts[0] in skip:
            # log/ 은 링크 스캔에는 포함해야 하므로 여기서 따로 건진다.
            if parts[0] == "log":
                link_sources.append(path)
            elif "sources" in parts[:-1]:
                link_targets.append(path)
            continue
        if rel.parts[0] == "sources":
            continue

        link_sources.append(path)
        if path.stem in ENTRY_POINT_STEMS:
            continue
        pages.append(path)

    for path in sorted(vault.rglob("*")):
        rel = path.relative_to(vault)
        if path.suffix == ".md" or not path.is_file() or any(part.startswith(".") for part in rel.parts):
            continue
        link_targets.append(path)

    return pages, link_sources, link_targets


def name_key(stem: str) -> str:
    """동명 판정 키. Obsidian 은 대소문자를 가리지 않고 링크를 풀 수 있고, macOS 는 한글 파일명을
    NFD 로 저장하기도 하므로 NFC 로 맞추고 casefold 한다."""
    return unicodedata.normalize("NFC", stem).casefold()


def collect_name_only(vault: Path, pages) -> list:
    """동명 비교에만 쓰는 파일: sources/ · inbox 등 검사 제외 폴더의 .md.

    Obsidian 은 [[이름]] 을 vault 전역에서 풀기 때문에 위키 페이지 이름이 이 파일들과 겹쳐도 링크가 엇갈린다.
    log/ 는 프로젝트마다 decisions.md 등이 있고 전체 경로로 링크하는 구조라 뺀다. 진입점(_MOC 등)도 뺀다.
    """
    page_set = set(pages)
    others = []
    for path in sorted(vault.rglob("*.md")):
        rel = path.relative_to(vault)
        if path in page_set or path.stem in ENTRY_POINT_STEMS:
            continue
        if any(part.startswith(".") for part in rel.parts) or rel.parts[0] == "log" or "log" in rel.parts[:-1]:
            continue
        others.append(path)
    return others


def build_index(pages, link_sources, link_targets, vault: Path):
    """Obsidian 링크 해석용 인덱스. basename 과 상대경로 둘 다로 찾을 수 있게 한다."""
    by_stem: dict = {}
    by_relpath: dict = {}
    for path in set(pages) | set(link_sources) | set(link_targets):
        rel = path.relative_to(vault)
        # Obsidian 은 .md 는 확장자 없이, 첨부는 확장자까지 붙인 이름으로 링크한다.
        if path.suffix == ".md":
            by_stem.setdefault(path.stem, []).append(rel)
            by_relpath[str(rel.with_suffix("")).replace(os.sep, "/")] = rel
        else:
            by_stem.setdefault(path.name, []).append(rel)
            by_relpath[str(rel).replace(os.sep, "/")] = rel
    return by_stem, by_relpath


# --- 검사 ------------------------------------------------------------------


def check_broken_links(link_sources, by_stem, by_relpath, vault: Path, issues: list):
    """축 2. 근접 후보 3개와 거리를 함께 제시하고, 거리 1 이하면 오타로 보고 W 로 낮춘다."""
    known = list(by_stem.keys())

    for path in link_sources:
        try:
            text = strip_code_blocks(path.read_text(encoding="utf-8", errors="replace"))
        except OSError:
            continue
        rel = relpath(path, vault)

        for raw_target in LINK_RE.findall(text):
            target = raw_target.strip()
            if not target:
                continue
            normalized = target.replace(os.sep, "/").removesuffix(".md")
            if normalized in by_relpath:
                continue
            if normalized.split("/")[-1] in by_stem:
                continue

            needle = normalized.split("/")[-1]
            scored = sorted(((levenshtein(needle, name), name) for name in known))[:3]
            if scored and scored[0][0] <= 1:
                severity = "W"
                note = "오타로 보임"
            else:
                severity = "S"
                note = "대상 없음"
            candidates = ", ".join("「%s」(거리 %d)" % (name, dist) for dist, name in scored) or "없음"

            issues.append(
                {
                    "axis": "broken-link",
                    "type": "unresolved",
                    "severity": severity,
                    "path": rel,
                    "detail": "[[%s]] → %s. 근접 후보: %s" % (target, note, candidates),
                }
            )


def check_orphans(pages, link_sources, vault: Path, meta: dict, issues: list):
    """축 1. 유입 링크가 0개인 페이지. created 가 최근일수록 등급을 낮춘다 (아직 연결 중일 수 있으므로)."""
    inbound: dict = {p.stem: 0 for p in pages}

    for path in link_sources:
        try:
            text = strip_code_blocks(path.read_text(encoding="utf-8", errors="replace"))
        except OSError:
            continue
        for raw_target in LINK_RE.findall(text):
            stem = raw_target.strip().replace(os.sep, "/").removesuffix(".md").split("/")[-1]
            if stem in inbound and path.stem != stem:
                inbound[stem] += 1

    today = date.today()
    for path in pages:
        if inbound.get(path.stem, 0) > 0:
            continue
        rel = relpath(path, vault)
        created = meta.get(rel, {}).get("created_date")
        if created is None:
            severity, age_text = "S", "created 없음"
        else:
            age = (today - created).days
            age_text = "created %s, %d일 경과" % (created.isoformat(), age)
            if age <= ORPHAN_INFO_DAYS:
                severity = "I"
            elif age <= ORPHAN_WARN_DAYS:
                severity = "W"
            else:
                severity = "S"
        issues.append(
            {
                "axis": "orphan",
                "type": "no-inbound-link",
                "severity": severity,
                "path": rel,
                "detail": "유입 링크 0개 (%s)" % age_text,
            }
        )


def check_stale(pages, vault: Path, meta: dict, issues: list):
    """축 4. runbook 은 낡으면 사고로 직결되므로 90일에 S, 원칙성 insight 는 오래돼도 유효하므로 I."""
    today = date.today()
    for path in pages:
        rel = relpath(path, vault)
        info = meta.get(rel, {})
        updated = info.get("updated_date")
        if updated is None:
            continue  # updated 누락은 축 5(schema)에서 잡는다

        age = (today - updated).days
        page_type = info.get("type")
        tags = set(info.get("tags") or [])

        if page_type == "runbook" and age > RUNBOOK_STALE_DAYS:
            severity = "S"
        elif age > STALE_DAYS:
            severity = "I" if (page_type == "insight" and tags & TIMELESS_TAGS) else "W"
        else:
            continue

        issues.append(
            {
                "axis": "stale",
                "type": "outdated",
                "severity": severity,
                "path": rel,
                "detail": "updated %s (%d일 경과, type=%s)" % (updated.isoformat(), age, page_type or "?"),
            }
        )


def check_schema(pages, vault: Path, meta: dict, issues: list, name_only=()):
    """축 5. frontmatter / 타입 / Takeaway callout / 관련 페이지 / 동명 파일."""
    for path in pages:
        rel = relpath(path, vault)
        info = meta.get(rel, {})

        def add(severity, kind, detail):
            issues.append(
                {"axis": "schema", "type": kind, "severity": severity, "path": rel, "detail": detail}
            )

        front = info.get("frontmatter")
        if front is None:
            add("S", "no-frontmatter", "frontmatter 없음 (type/tags/source/created/updated 필요)")
            continue

        for key in REQUIRED_KEYS:
            if key not in front or front[key] in ("", None, []):
                add(
                    "S" if key in HARD_REQUIRED_KEYS else "W",
                    "missing-key",
                    "frontmatter 에 '%s' 누락" % key,
                )

        page_type = front.get("type")
        if page_type and page_type not in VALID_TYPES:
            add("S", "invalid-type", "type '%s' 는 허용된 7종이 아님 (%s)" % (page_type, ", ".join(sorted(VALID_TYPES))))

        for key in ("created", "updated"):
            if front.get(key) and info.get("%s_date" % key) is None:
                add("W", "bad-date", "%s '%s' 가 YYYY-MM-DD 형식이 아님" % (key, front[key]))

        if not info.get("has_takeaway"):
            add("W", "no-takeaway", "'> [!important] 핵심 Takeaway (...)' callout 없음")

        if not info.get("has_related"):
            add("I", "no-related", "'관련 페이지' 섹션 없음 (교차참조 최소 1개 권장)")

    # 동명 파일: 위키 페이지끼리 + 위키 페이지와 sources·inbox 사이. 대소문자·한글 정규화 차이는 같은 이름으로 본다.
    # 위키 페이지가 하나도 없는 묶음(sources·inbox 끼리)은 고칠 수 있는 쪽이 없으므로 보고하지 않는다.
    groups: dict = {}
    page_set = set(pages)
    for path in list(pages) + list(name_only):
        groups.setdefault(name_key(path.stem), []).append(path)
    for key, paths in sorted(groups.items()):
        page_members = [p for p in paths if p in page_set]
        if len(paths) < 2 or not page_members:
            continue
        rels = [relpath(p, vault) for p in paths]
        variant = "" if len({p.stem for p in paths}) == 1 else " (대소문자·표기만 다름)"
        for path in page_members:
            issues.append(
                {
                    "axis": "schema",
                    "type": "duplicate-filename",
                    "severity": "S",
                    "path": relpath(path, vault),
                    "detail": "동명 파일 %d개%s — Obsidian 링크 [[%s]] 가 어디로 갈지 보장되지 않음: %s"
                    % (len(paths), variant, path.stem, ", ".join(rels)),
                }
            )


def load_meta(pages, vault: Path) -> dict:
    meta: dict = {}
    for path in pages:
        rel = relpath(path, vault)
        try:
            text = path.read_text(encoding="utf-8", errors="replace")
        except OSError:
            meta[rel] = {"frontmatter": None}
            continue
        front = parse_frontmatter(text)
        body = strip_code_blocks(text)
        entry = {
            "frontmatter": front,
            "has_takeaway": bool(TAKEAWAY_RE.search(body)),
            "has_related": bool(RELATED_RE.search(body)),
        }
        if front:
            entry["type"] = front.get("type")
            tags = front.get("tags")
            entry["tags"] = tags if isinstance(tags, list) else ([tags] if tags else [])
            entry["created_date"] = parse_date(front.get("created"))
            entry["updated_date"] = parse_date(front.get("updated"))
        meta[rel] = entry
    return meta


# --- 출력 ------------------------------------------------------------------

AXIS_LABEL = {
    "orphan": "1. 고아 문서",
    "broken-link": "2. 깨진 링크",
    "stale": "4. stale",
    "schema": "5. schema 위반",
}
AXIS_ORDER = ["orphan", "broken-link", "stale", "schema"]
SEVERITY_ORDER = {"S": 0, "W": 1, "I": 2}


def summarize(issues: list) -> dict:
    counts = {axis: {"S": 0, "W": 0, "I": 0} for axis in AXIS_ORDER}
    for issue in issues:
        counts[issue["axis"]][issue["severity"]] += 1
    return counts


def print_text(vault: Path, pages, issues: list, counts: dict) -> None:
    print("위키 건강검진 — %s" % date.today().isoformat())
    print("vault: %s (페이지 %d개)" % (vault, len(pages)))
    print("축 3(log 모순)은 의미 판정이 필요하므로 이 스크립트가 검사하지 않습니다.")
    print()

    for axis in AXIS_ORDER:
        rows = [i for i in issues if i["axis"] == axis]
        rows.sort(key=lambda i: (SEVERITY_ORDER[i["severity"]], i["path"]))
        stat = counts[axis]
        print("## %s  (S %d / W %d / I %d)" % (AXIS_LABEL[axis], stat["S"], stat["W"], stat["I"]))
        if not rows:
            print("  이상 없음")
        for issue in rows:
            print("  [%s] %s: %s" % (issue["severity"], issue["path"], issue["detail"]))
        print()

    total = {key: sum(c[key] for c in counts.values()) for key in ("S", "W", "I")}
    print("합계: S %d / W %d / I %d" % (total["S"], total["W"], total["I"]))


def main() -> None:
    parser = argparse.ArgumentParser(description="위키 건강검진 (축 1/2/4/5)")
    parser.add_argument("--vault", default=None, help="vault 경로 (미지정 시 $VAULT_ROOT)")
    parser.add_argument("--json", action="store_true", help="JSON 으로 출력")
    args = parser.parse_args()

    raw = args.vault or os.environ.get("VAULT_ROOT", "")
    if not raw.strip():
        fail(
            "VAULT_ROOT 가 설정되지 않았습니다 (--vault 도 없음). 경로를 추측하지 않습니다.\n"
            "vault 가 아직 없다면 /hch16:init 으로 먼저 만드세요.\n"
            '있다면 셸 rc 에 export VAULT_ROOT="/path/to/your/vault" 를 추가하세요.'
        )

    vault = Path(raw).expanduser()
    if not vault.is_dir():
        fail("vault 경로가 디렉토리가 아닙니다: %s" % vault)
    vault = vault.resolve()

    skip = excluded_dirs()
    pages, link_sources, link_targets = collect_files(vault, skip)
    meta = load_meta(pages, vault)
    by_stem, by_relpath = build_index(pages, link_sources, link_targets, vault)

    issues: list = []
    check_orphans(pages, link_sources, vault, meta, issues)
    check_broken_links(link_sources, by_stem, by_relpath, vault, issues)
    check_stale(pages, vault, meta, issues)
    check_schema(pages, vault, meta, issues, collect_name_only(vault, pages))

    counts = summarize(issues)

    if args.json:
        json.dump(
            {
                "vault": str(vault),
                "scanned_pages": len(pages),
                "scanned_link_sources": len(link_sources),
                "excluded_dirs": sorted(skip),
                "axes": counts,
                "note": "축 3(log 모순)은 LLM 이 직접 판정한다.",
                "issues": issues,
            },
            sys.stdout,
            ensure_ascii=False,
            indent=2,
        )
        sys.stdout.write("\n")
    else:
        print_text(vault, pages, issues, counts)


if __name__ == "__main__":
    main()
