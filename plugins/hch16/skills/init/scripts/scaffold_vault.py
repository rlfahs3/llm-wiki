#!/usr/bin/env python3
"""LLM Wiki v3 vault 부트스트랩.

$VAULT_ROOT 아래에 sources/log/wiki 3계층 구조와 운영 규칙 문서를 만든다.
이미 존재하는 파일은 무조건 skip 하므로 몇 번을 실행해도 안전하다 (멱등).

결과는 JSON 으로 stdout 에 출력한다. 실패 시 {"error": ...} + exit 2.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from datetime import date
from pathlib import Path

# 템플릿은 스킬 디렉토리 기준 상대 경로에서만 읽는다 (설치 위치에 의존하지 않기 위해).
TEMPLATE_DIR = Path(__file__).resolve().parent.parent / "references" / "templates"

GLOBAL_INCLUDE_HEADER = "# --- LLM Wiki v3 (auto-added by /hch16:init) ---"

# vault 최상위 고정 디렉토리
BASE_DIRS = [
    "sources",
    "sources/회의록",
    "sources/외부문서",
    "sources/incidents",
    "log",
    "log/ADR",
    "wiki",
]

# 프로젝트 하위 고정 디렉토리
PROJECT_DIRS = ["sources", "log"]

VALID_LOG_KINDS = ["decisions", "incidents", "deployments"]


def fail(message: str, code: int = 2) -> None:
    """JSON 에러를 출력하고 종료한다."""
    json.dump({"error": message}, sys.stdout, ensure_ascii=False, indent=2)
    sys.stdout.write("\n")
    sys.exit(code)


def read_template(name: str) -> str:
    path = TEMPLATE_DIR / name
    if not path.is_file():
        fail(f"템플릿을 찾을 수 없습니다: {path}")
    return path.read_text(encoding="utf-8")


def render(name: str, ctx: dict) -> str:
    """{{KEY}} 단순 문자열 치환. 템플릿 엔진을 쓰지 않는다."""
    text = read_template(name)
    for key, value in ctx.items():
        text = text.replace("{{" + key + "}}", value)
    return text


def ensure_dir(path: Path, created: list, skipped: list, vault: Path) -> None:
    rel = str(path.relative_to(vault))
    if path.is_dir():
        skipped.append(rel)
        return
    path.mkdir(parents=True, exist_ok=True)
    created.append(rel)


def write_if_absent(path: Path, content: str, created: list, skipped: list, vault: Path) -> None:
    """존재하면 무조건 skip. 덮어쓰기는 어떤 경우에도 하지 않는다."""
    rel = str(path.relative_to(vault))
    if path.exists():
        skipped.append(rel)
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")
    created.append(rel)


def add_global_include(vault: Path, first_project: str, added: list, skipped: list, warnings: list) -> None:
    """~/.claude/CLAUDE.md 에 @include 3줄을 append 한다.

    @include 는 환경변수를 확장하지 않으므로 반드시 절대경로를 박는다.
    이미 같은 라인이 있으면 skip 하고, 다른 vault 를 가리키는 라인은 경고만 남긴다 (자동 삭제 금지).
    """
    target = Path.home() / ".claude" / "CLAUDE.md"

    # 경로 구분자는 항상 '/' 로 쓴다. Windows 의 '\' 를 그대로 넣으면 @import 파싱에서
    # 이스케이프로 오해될 수 있다. POSIX 에서는 str() 과 결과가 같으므로 부작용이 없다.
    base = vault.as_posix()
    lines = [f"@{base}/CLAUDE.md", f"@{base}/_INDEX.md"]
    if first_project:
        lines.append(f"@{base}/wiki/{first_project}/_MOC.md")

    existing = target.read_text(encoding="utf-8") if target.is_file() else ""

    for line in existing.splitlines():
        stripped = line.strip()
        if not stripped.startswith("@"):
            continue
        if stripped.endswith("/CLAUDE.md") and stripped not in lines and "wiki" not in stripped.lower():
            warnings.append(
                f"~/.claude/CLAUDE.md 에 다른 vault 를 가리키는 것으로 보이는 @include 가 있습니다: "
                f"{stripped} — 자동으로 지우지 말고 사용자에게 확인하세요."
            )

    missing = [line for line in lines if line not in existing.splitlines()]
    for line in lines:
        if line not in missing:
            skipped.append(line)

    if not missing:
        return

    target.parent.mkdir(parents=True, exist_ok=True)
    block = ""
    if existing and not existing.endswith("\n"):
        block += "\n"
    if GLOBAL_INCLUDE_HEADER not in existing:
        block += f"\n{GLOBAL_INCLUDE_HEADER}\n"
    block += "\n".join(missing) + "\n"

    with target.open("a", encoding="utf-8") as handle:
        handle.write(block)
    added.extend(missing)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="LLM Wiki v3 vault 를 $VAULT_ROOT 아래에 부트스트랩한다.",
    )
    parser.add_argument("--user-name", required=True, help="사용자 이름")
    parser.add_argument("--user-email", default="", help="사용자 이메일 (선택, 공란 허용)")
    parser.add_argument("--user-perspective", required=True, help="직무 관점 한 문구 (예: 백엔드 서버 개발자)")
    parser.add_argument("--first-project", default="", help="첫 프로젝트명 (IDE 프로젝트 폴더명과 동일하게)")
    parser.add_argument("--vault-label", default="LLM Wiki", help="vault 별칭 (기본: LLM Wiki)")
    parser.add_argument(
        "--no-global-include",
        action="store_true",
        help="~/.claude/CLAUDE.md 를 건드리지 않는다",
    )
    return parser


def main() -> None:
    args = build_parser().parse_args()

    raw_root = os.environ.get("VAULT_ROOT", "").strip()
    if not raw_root:
        fail(
            "VAULT_ROOT 가 설정되지 않았습니다. 경로를 추측하지 않습니다. "
            ' 셸 rc 에 export VAULT_ROOT="/path/to/your/vault" 를 추가한 뒤 새 셸에서 다시 실행하세요.'
        )

    vault = Path(raw_root).expanduser()
    if vault.exists() and not vault.is_dir():
        fail(f"VAULT_ROOT 가 디렉토리가 아닙니다: {vault}")
    vault = vault.resolve() if vault.exists() else Path(os.path.abspath(str(vault)))

    warnings: list = []
    if vault.is_dir():
        top_level_md = [p for p in vault.glob("*.md")]
        if len(top_level_md) >= 5:
            warnings.append(
                f"VAULT_ROOT 최상위에 .md 파일이 {len(top_level_md)}개 있습니다. "
                "다른 용도의 디렉토리일 수 있으니 사용자에게 재확인하세요."
            )

    project = args.first_project.strip()
    if project and (" " in project or any(ord(ch) > 0x7F for ch in project)):
        warnings.append(
            f"프로젝트명 '{project}' 에 공백 또는 비ASCII 문자가 있습니다. "
            "IDE 프로젝트 폴더명과 일치하는지 재확인하세요."
        )

    ctx = {
        "USER_NAME": args.user_name.strip(),
        "USER_EMAIL": args.user_email.strip() or "-",
        "USER_PERSPECTIVE": args.user_perspective.strip(),
        "FIRST_PROJECT": project or "<프로젝트명>",
        "VAULT_LABEL": args.vault_label.strip() or "LLM Wiki",
        "VAULT_ROOT": str(vault),
        "TODAY": date.today().isoformat(),
        "LOG_SCOPE": "전역",
    }

    dirs_created: list = []
    dirs_skipped: list = []
    files_created: list = []
    files_skipped: list = []

    vault.mkdir(parents=True, exist_ok=True)

    for rel in BASE_DIRS:
        ensure_dir(vault / rel, dirs_created, dirs_skipped, vault)

    write_if_absent(vault / "CLAUDE.md", render("CLAUDE.md.tpl", ctx), files_created, files_skipped, vault)
    write_if_absent(vault / "_INDEX.md", render("_INDEX.md.tpl", ctx), files_created, files_skipped, vault)

    for kind in VALID_LOG_KINDS + ["history"]:
        write_if_absent(
            vault / "log" / f"{kind}.md",
            render(f"log-{kind}.md.tpl", ctx),
            files_created,
            files_skipped,
            vault,
        )

    if project:
        project_root = vault / "wiki" / project
        ensure_dir(project_root, dirs_created, dirs_skipped, vault)
        for rel in PROJECT_DIRS:
            ensure_dir(project_root / rel, dirs_created, dirs_skipped, vault)

        write_if_absent(
            project_root / "_MOC.md",
            render("_MOC.md.tpl", ctx),
            files_created,
            files_skipped,
            vault,
        )

        project_ctx = dict(ctx, LOG_SCOPE=f"wiki/{project}")
        for kind in VALID_LOG_KINDS:
            write_if_absent(
                project_root / "log" / f"{kind}.md",
                render(f"log-{kind}.md.tpl", project_ctx),
                files_created,
                files_skipped,
                vault,
            )
    else:
        warnings.append("--first-project 가 비어 있어 wiki/<프로젝트> 를 만들지 않았습니다.")

    include_added: list = []
    include_skipped: list = []
    if args.no_global_include:
        include_skipped.append("(--no-global-include 로 건너뜀)")
    else:
        add_global_include(vault, project, include_added, include_skipped, warnings)

    result = {
        "vault": str(vault),
        "dirs_created": dirs_created,
        "dirs_skipped": dirs_skipped,
        "files_created": files_created,
        "files_skipped": files_skipped,
        "global_include_added": include_added,
        "global_include_skipped": include_skipped,
        "warnings": warnings,
    }
    json.dump(result, sys.stdout, ensure_ascii=False, indent=2)
    sys.stdout.write("\n")


if __name__ == "__main__":
    main()
