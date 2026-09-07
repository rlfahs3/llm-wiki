#!/usr/bin/env bash
# 배포 diff 의 ref 범위를 4단 우선순위로 결정한다.
#   1) wiki/<project>/log/deployments.md 최상단 커밋 SHA  -> <sha>..HEAD
#   2) origin/main 존재                                   -> origin/main..HEAD
#   3) 최근 태그                                          -> <tag>..HEAD
#   4) 폴백                                               -> HEAD~10..HEAD
# 현재 작업 디렉토리가 대상 git 저장소여야 한다.
set -euo pipefail
: "${VAULT_ROOT:?VAULT_ROOT 가 설정되지 않았습니다. 셸 rc 에 export VAULT_ROOT=/path/to/your/vault 를 추가한 뒤 새 셸에서 다시 실행하세요.}"

project="${1:-}"
if [ -z "$project" ]; then
  echo "사용법: resolve_ref_range.sh <project>" >&2
  exit 64
fi

if ! git rev-parse --git-dir >/dev/null 2>&1; then
  echo "현재 디렉토리가 git 저장소가 아닙니다. 대상 프로젝트 디렉토리에서 실행하세요." >&2
  exit 3
fi

emit() {
  # $1=range  $2=근거
  echo "range=$1"
  echo "source=$2"
  exit 0
}

# --- 1순위: deployments.md 최상단 SHA -------------------------------------
deployments="$VAULT_ROOT/wiki/$project/log/deployments.md"
if [ -f "$deployments" ]; then
  # 7~40자 hex 를 위에서부터 훑어 첫 번째로 git 이 실제로 아는 커밋을 채택한다.
  while read -r sha; do
    [ -n "$sha" ] || continue
    if git cat-file -e "${sha}^{commit}" 2>/dev/null; then
      emit "${sha}..HEAD" "deployments.md 최상단 SHA"
    fi
  done <<EOF
$(grep -oE '\b[0-9a-f]{7,40}\b' "$deployments" 2>/dev/null | head -n 20)
EOF
fi

# --- 2순위: origin/main ----------------------------------------------------
if git rev-parse --verify --quiet origin/main >/dev/null 2>&1; then
  emit "origin/main..HEAD" "origin/main"
fi

# --- 3순위: 최근 태그 ------------------------------------------------------
tag="$(git describe --tags --abbrev=0 2>/dev/null || true)"
if [ -n "$tag" ]; then
  emit "${tag}..HEAD" "최근 태그 ${tag}"
fi

# --- 4순위: 폴백 -----------------------------------------------------------
echo "range=HEAD~10..HEAD"
echo "source=폴백(HEAD~10). 범위가 부정확할 수 있으니 사용자에게 반드시 알릴 것"
