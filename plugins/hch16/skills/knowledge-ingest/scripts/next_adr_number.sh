#!/usr/bin/env bash
# log/ADR/ 을 스캔해 다음 ADR 번호를 4자리 zero-pad 로 출력한다.
# 번호는 기억이나 추측이 아니라 항상 실제 디렉토리에서 계산한다 (중복 발급 방지).
set -euo pipefail
: "${VAULT_ROOT:?VAULT_ROOT 가 설정되지 않았습니다. 셸 rc 에 export VAULT_ROOT=/path/to/your/vault 를 추가한 뒤 새 셸에서 다시 실행하세요.}"

adr_dir="$VAULT_ROOT/log/ADR"

if [ ! -d "$adr_dir" ]; then
  echo "0001"
  exit 0
fi

# xargs/basename 을 쓰지 않는다. 입력이 비면 basename 이 인자 없이 실행돼 실패하고,
# pipefail + set -e 조합에서 스크립트가 그대로 죽는다 (빈 ADR 디렉토리에서 아무 것도 출력되지 않음).
last="$(
  find "$adr_dir" -maxdepth 1 -type f -name 'ADR-*.md' 2>/dev/null \
    | sed -n 's|.*/ADR-\([0-9][0-9][0-9][0-9]\)-.*\.md$|\1|p' \
    | sort -n \
    | tail -n 1 || true
)"

if [ -z "${last:-}" ]; then
  echo "0001"
else
  # 10# 접두사로 0007 같은 값이 8진수로 해석되는 것을 막는다.
  printf '%04d\n' "$((10#${last} + 1))"
fi
