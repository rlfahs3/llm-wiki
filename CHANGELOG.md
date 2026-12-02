# Changelog

이 프로젝트는 [Keep a Changelog](https://keepachangelog.com/) 형식을 따른다.

## [0.2.1] — 2026-11-04

### Added

- **`/hch16:knowledge-ingest` Step 5-1 — 전역 insight 대조.** 적재할 때마다 이번 자료가 기존 insight 를
  지지하는지(근거 추가) / 조건이 붙는지(조건·반례 추가) / 뒤집는지(`반박` 라벨 새 insight)를 대조하고,
  보고 포맷에 `대조` 줄을 추가했다. 외부 출처뿐인 주장을 내 경험으로 검증하기 위함.

### Fixed

- **`/hch16:wiki-lint` 깨진 링크 오탐.** `lint_vault.py` 가 `sources/` (전역·프로젝트) 원본과 `.md` 가 아닌
  첨부(pdf·png·json·xlsx)를 링크 대상 인덱스에 넣지 않아, 실제로 있는 파일을 가리키는 링크를 전부 깨진 링크로
  보고했다 (실제 vault 기준 937건 중 936건 오탐). 둘 다 검사 대상은 아니지만 링크 대상으로는 인덱싱한다.
  첨부는 Obsidian 처럼 확장자까지 붙인 이름으로 매칭한다.
- **동명 파일 검사가 대소문자만 다른 이름을 놓침.** 위키 페이지 `PLUS Workspace MVP 설명회` 와 inbox 의
  `plus workspace mvp 설명회` 처럼 대소문자만 다른 이름이 링크를 엇갈리게 했는데 두 검사 모두 통과했다 (2026-12-02).
  - `lint_vault.py` (축 5): 이름을 NFC 정규화 + casefold 로 비교하고, 비교 대상을 위키 페이지끼리에서
    위키 페이지 ↔ sources·inbox 까지 넓혔다. log/ (프로젝트마다 decisions.md 등, 전체 경로 링크)와
    `_MOC` 등 진입점은 제외. 위키 페이지가 없는 묶음(sources·inbox 끼리)은 고칠 쪽이 없어 보고하지 않는다.
  - `check_duplicate_slug.sh`: `find -name`(대소문자 구분) 대신 같은 기준으로 비교한다.
    python3 실행 오류를 삼키지 않게 해 "중복 있음"이 "OK"로 나오는 일을 막았다.

## [0.2.0] — 2026-09-07

위키 스키마 **v3** 기준으로 재구성한 첫 공개 버전.

### Added

- **마켓플레이스 구성** — `.claude-plugin/marketplace.json` + `plugins/hch16/` 단일 플러그인.
  슬래시 커맨드 네임스페이스는 `/hch16:<skill>`.
- **`/hch16:init`** — vault 부트스트랩(1회성). `VAULT_ROOT` 검증 → AskUserQuestion 5개 입력 →
  `scaffold_vault.py` 로 폴더·파일 생성 → `~/.claude/CLAUDE.md` 에 `@include` 3줄 추가.
  존재하는 파일은 무조건 skip 하는 **멱등** 동작.
- **`/hch16:knowledge-ingest`** — 자료 3계층 적재. 원본 자료가 있으면 Full 8단계
  (sources 저장 → wiki 병합 → log prepend), 기록만 원하면 Query 모드(log 만).
  `next_adr_number.sh`, `check_duplicate_slug.sh` 동봉.
- **`/hch16:ship`** — 배포 → 위키 동기화. 4단 우선순위로 ref 범위를 정하고, 영향 페이지 후보를 뽑아
  **페이지별 구체 diff** 를 제안하고, 승인된 것만 적용한 뒤 커밋 SHA 와 함께 deployments log 에 기록.
  `resolve_ref_range.sh`, `list_candidate_pages.sh`, `process_queue.sh` 동봉.
- **`/hch16:wiki-lint`** — 5축 건강검진(고아 / 깨진 링크 / log 모순 / stale / schema).
  축 1·2·4·5 는 `lint_vault.py`, 축 3(ADR status 모순)만 LLM 직접 판정.
- **템플릿 7종** — `CLAUDE.md`(운영 규칙 SOT), `_INDEX.md`, `_MOC.md`, log 4종.
  `{{KEY}}` 단순 문자열 치환 방식(템플릿 엔진 없음).
- **환경변수 2종** — `VAULT_ROOT`(필수), `EXTRA_EXCLUDE_DIRS`(선택).

### Changed

- **`raw/` → `sources/`** — 3계층 이름을 sources / log / wiki 로 통일했다.
  `raw` 는 "가공 전"이라는 뉘앙스만 있고 "손대면 안 된다"는 규약을 담지 못했다.
- **ADR 본문 분리를 필수화** — 이전에는 `decisions.md` 안에 본문을 그대로 쓰기도 했다.
  이제 본문은 `log/ADR/ADR-####-<slug>.md`, `decisions.md` 에는 1줄 요약 + `[[링크]]` 만.
- **stale 판정을 타입별로 분리** — 일괄 180일이 아니라 `runbook` 90일(S), 원칙성 `insight` 는 I 로 완화.
  모든 문서에 같은 기준을 적용하면 경고가 많아져 전부 무시하게 된다.
- **vault 경로 추측 제거** — 이전에는 홈 디렉토리 하위를 탐색했다. 이제 `VAULT_ROOT` 가 없으면
  **추측하지 않고 즉시 종료**한다. 의도하지 않은 위치에 수십 개 파일이 생기는 사고를 막기 위해서다.

### Documentation

- `references/path-routing.md` — 타입 × 소속 → 저장 경로·log 대상 라우팅 표와 소속 판단 플로차트.
- `references/adr-template.md` — status / adr_number / superseded_by frontmatter,
  맥락·결정·대안·결과·검증계획 절.
- `references/examples.md` — pr / incident / adr / meeting 4타입 + Query 모드 실행 예시.
- `references/keyword-index.md` — 코드 변경 유형 → 위키 검색 키워드 매핑.
- `references/severity-matrix.md` — 축 × 세부 유형별 S/W/I 등급표와 등급 기준의 근거.
- `README.md` — 설치, 스킬 표, 운영 원칙, `--queue` 부록(git hook 은 안내만), 환경변수, Trade-offs.

### Migration

v2 이하(폴더명 `raw/`, ADR 본문이 `decisions.md` 에 인라인)에서 올라오는 경우:

1. `raw/` → `sources/` 로 폴더명 변경. 파일 내용은 **건드리지 않는다.**
2. `decisions.md` 안에 본문째 들어 있는 ADR 을 `log/ADR/ADR-####-<slug>.md` 로 옮기고,
   원래 자리에는 1줄 요약 + `[[링크]]` 만 남긴다. 번호는 `next_adr_number.sh` 로 순차 발급.
3. `/hch16:init` 을 다시 실행한다. 기존 파일은 전부 skip 되고 빠진 폴더·파일만 채워진다.
4. `~/.claude/CLAUDE.md` 에 예전 vault 를 가리키는 `@include` 라인이 있으면 **자동으로 지워지지 않는다.**
   직접 확인하고 정리한다.
5. `/hch16:wiki-lint` 를 돌려 마이그레이션 중 깨진 링크를 잡는다.
