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

# 대소문자와 한글 정규화(NFC/NFD) 차이는 같은 이름으로 본다.
# Obsidian 은 대소문자를 가리지 않고 링크를 풀 수 있어, 'ABC.md' 와 'abc.md' 도 링크가 엇갈린다.
found="$(
  python3 -c '
import os, sys, unicodedata
root, slug = sys.argv[1], sys.argv[2]
key = unicodedata.normalize("NFC", slug).casefold()
for d, dirs, files in os.walk(root):
    dirs[:] = [x for x in dirs if x not in (".git", ".obsidian", ".trash")]
    for f in files:
        if f.endswith(".md") and unicodedata.normalize("NFC", f[:-3]).casefold() == key:
            print(os.path.join(d, f))
' "$VAULT_ROOT" "$slug"
)"

if [ -n "$found" ]; then
  echo "중복: '${slug}.md' 와 같은 이름(대소문자·표기 차이 포함)이 이미 존재합니다. 다른 이름을 쓰거나 기존 페이지를 갱신하세요."
  echo "$found"
  exit 2
fi

echo "OK: '${slug}.md' 는 vault 전역에서 중복되지 않습니다 (대소문자·표기 차이 포함)."
