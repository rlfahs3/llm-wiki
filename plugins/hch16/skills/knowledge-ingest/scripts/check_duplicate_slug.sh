#!/usr/bin/env bash
# vault 전역에서 <slug>.md 중복을 확인한다.
# Obsidian 은 [[파일명]] 을 vault 전역에서 해석하므로, 동명 파일이 둘이면 링크가 어디로 갈지 보장되지 않는다.
# 충돌이 있으면 목록을 출력하고 exit 2 로 끝낸다.
set -euo pipefail
: "${VAULT_ROOT:?VAULT_ROOT 가 설정되지 않았습니다. 셸 rc 에 export VAULT_ROOT=/path/to/your/vault 를 추가한 뒤 새 셸에서 다시 실행하세요.}"

slug="${1:-}"
if [ -z "$slug" ]; then
  echo "사용법: check_duplicate_slug.sh <slug>   (예: check_duplicate_slug.sh 재시도-백오프)" >&2
  exit 64
fi

# .md 를 붙여서 넘겨도 동작하게 정규화한다.
slug="${slug%.md}"

found="$(
  find "$VAULT_ROOT" -type f -name "${slug}.md" \
    -not -path "*/.git/*" \
    -not -path "*/.obsidian/*" \
    -not -path "*/.trash/*" 2>/dev/null || true
)"

if [ -n "$found" ]; then
  echo "중복: '${slug}.md' 가 이미 존재합니다. 다른 이름을 쓰거나 기존 페이지를 갱신하세요."
  echo "$found"
  exit 2
fi

echo "OK: '${slug}.md' 는 vault 전역에서 중복되지 않습니다."
