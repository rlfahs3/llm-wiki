#!/usr/bin/env bash
# 배포 영향을 받았을 수 있는 위키 페이지 후보를 나열한다.
#   - 파일명(제목)에 키워드가 걸리는 페이지
#   - 본문에 키워드가 걸리는 페이지
#   - runbook / 용어집(dictionary) / 설계 가이드(design-guide) 계열 저인망
# 출력은 $VAULT_ROOT 기준 상대경로, 중복 제거.
set -euo pipefail
: "${VAULT_ROOT:?VAULT_ROOT 가 설정되지 않았습니다. 셸 rc 에 export VAULT_ROOT=/path/to/your/vault 를 추가한 뒤 새 셸에서 다시 실행하세요.}"

project="${1:-}"
if [ -z "$project" ]; then
  echo "사용법: list_candidate_pages.sh <project> [키워드...]" >&2
  exit 64
fi
shift

root="$VAULT_ROOT/wiki/$project"
if [ ! -d "$root" ]; then
  echo "위키 프로젝트 폴더가 없습니다: wiki/$project" >&2
  echo "IDE 프로젝트 폴더명과 일치하는지 확인하거나, 사용자에게 매핑을 물어보세요." >&2
  exit 3
fi

tmp="$(mktemp)"
trap 'rm -f "$tmp"' EXIT

collect() {
  # sources/ 와 log/ 는 후보에서 제외한다 (불변 원본 / prepend-only 로그).
  while read -r path; do
    [ -n "$path" ] || continue
    case "$path" in
      */sources/*|*/log/*) continue ;;
    esac
    printf '%s\n' "${path#"$VAULT_ROOT"/}" >>"$tmp"
  done
}

for kw in "$@"; do
  [ -n "$kw" ] || continue
  find "$root" -type f -name "*${kw}*.md" 2>/dev/null | collect
  grep -rl --include='*.md' -F -- "$kw" "$root" 2>/dev/null | collect
done

# 저인망: 코드 변경에 자주 영향받는 계열
for pat in runbook dictionary 용어 design-guide 가이드 절차; do
  find "$root" -type f -name "*${pat}*.md" 2>/dev/null | collect
done
grep -rl --include='*.md' -E '^type:[[:space:]]*runbook' "$root" 2>/dev/null | collect

sort -u "$tmp"
