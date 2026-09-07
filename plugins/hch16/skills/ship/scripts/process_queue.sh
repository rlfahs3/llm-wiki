#!/usr/bin/env bash
# ~/.claude/pending_ships.json (밀린 배포 큐) 를 원자적으로 조작한다.
#
#   peek         다음 1건을 출력 (제거하지 않음)
#   list         전체 대기 목록 출력
#   dequeue      맨 앞 1건을 제거하고 출력 (처리 완료 후 호출)
#   purge-stale  origin 에 도달하지 못하는 SHA(리베이스/강제푸시로 사라진 커밋) 제거
#
# 동시 실행 안전성을 위해 fcntl.flock 으로 잠그고, tempfile -> os.replace 로 교체한다.
# 큐에 항목을 넣는 git hook 은 이 레포에 포함하지 않는다 (README 부록 참고).
set -euo pipefail
: "${VAULT_ROOT:?VAULT_ROOT 가 설정되지 않았습니다. 셸 rc 에 export VAULT_ROOT=/path/to/your/vault 를 추가한 뒤 새 셸에서 다시 실행하세요.}"

cmd="${1:-}"
case "$cmd" in
  peek|list|dequeue|purge-stale) ;;
  *)
    echo "사용법: process_queue.sh peek|list|dequeue|purge-stale" >&2
    exit 64
    ;;
esac

python3 - "$cmd" <<'PY'
import fcntl
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

QUEUE = Path.home() / ".claude" / "pending_ships.json"
EMPTY = {"version": 1, "items": []}


def load(handle):
    handle.seek(0)
    raw = handle.read().strip()
    if not raw:
        return dict(EMPTY)
    try:
        data = json.loads(raw)
    except json.JSONDecodeError:
        print("큐 파일이 손상되었습니다: %s — 수동 확인이 필요합니다." % QUEUE, file=sys.stderr)
        sys.exit(3)
    data.setdefault("version", 1)
    data.setdefault("items", [])
    return data


def save(data):
    """tempfile -> os.replace 로 원자 교체한다. 중간에 죽어도 큐가 반쪽 상태로 남지 않는다."""
    QUEUE.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=str(QUEUE.parent), prefix=".pending_ships.", suffix=".tmp")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as out:
            json.dump(data, out, ensure_ascii=False, indent=2)
            out.write("\n")
            out.flush()
            os.fsync(out.fileno())
        os.replace(tmp, QUEUE)
    except BaseException:
        if os.path.exists(tmp):
            os.unlink(tmp)
        raise


def describe(item, index=None):
    prefix = "" if index is None else "[%d] " % index
    return "%s%s | %s | %s | queued_at=%s" % (
        prefix,
        item.get("project", "?"),
        (item.get("sha") or "?")[:12],
        item.get("repo_path", "?"),
        item.get("queued_at", "?"),
    )


def reachable_from_origin(item):
    """git branch -r --contains <sha> 로 origin 도달 가능 여부를 확인한다."""
    repo = item.get("repo_path")
    sha = item.get("sha")
    if not repo or not sha or not Path(repo).is_dir():
        return False
    try:
        result = subprocess.run(
            ["git", "-C", repo, "branch", "-r", "--contains", sha],
            capture_output=True,
            text=True,
            timeout=30,
        )
    except (OSError, subprocess.SubprocessError):
        return False
    if result.returncode != 0:
        return False
    return any(line.strip().startswith("origin/") for line in result.stdout.splitlines())


def main():
    cmd = sys.argv[1]

    QUEUE.parent.mkdir(parents=True, exist_ok=True)
    if not QUEUE.exists():
        QUEUE.write_text(json.dumps(EMPTY, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    with QUEUE.open("r+", encoding="utf-8") as handle:
        fcntl.flock(handle.fileno(), fcntl.LOCK_EX)
        try:
            data = load(handle)
            items = data["items"]

            if cmd == "list":
                if not items:
                    print("대기 중인 배포 없음.")
                    return
                print("대기 %d건 (1건당 interactive 세션 1회가 필요합니다):" % len(items))
                for i, item in enumerate(items, 1):
                    print("  " + describe(item, i))

            elif cmd == "peek":
                if not items:
                    print("대기 중인 배포 없음.")
                    return
                print(describe(items[0]))

            elif cmd == "dequeue":
                if not items:
                    print("대기 중인 배포 없음.")
                    return
                head = items.pop(0)
                save(data)
                print("dequeued: " + describe(head))

            elif cmd == "purge-stale":
                kept, dropped = [], []
                for item in items:
                    (kept if reachable_from_origin(item) else dropped).append(item)
                if dropped:
                    data["items"] = kept
                    save(data)
                print("유지 %d건 / 제거 %d건 (origin 에서 도달 불가)" % (len(kept), len(dropped)))
                for item in dropped:
                    print("  removed: " + describe(item))
        finally:
            fcntl.flock(handle.fileno(), fcntl.LOCK_UN)


if __name__ == "__main__":
    main()
PY
