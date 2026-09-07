---
name: wiki-lint
description: 개인 지식 위키의 건강 상태를 5축(고아 문서 / 깨진 링크 / log 모순 / stale 문서 / schema 위반)으로 점검하고 고정 포맷 리포트를 만든다. 축 1·2·4·5 는 lint_vault.py 가 기계적으로 검사하고, 축 3(ADR 본문 status 와 decisions.md 요약의 모순, ADR 번호 중복·빈자리)은 의미 판정이 필요해 LLM 이 직접 확인한다. 사용자가 "위키 건강검진", "wiki lint", "위키 점검해줘", "링크 깨진 거 찾아줘", "고아 페이지 확인", "오래된 문서 찾아줘", "위키 정리할 거 있나" 라고 하거나 /hch16:wiki-lint 를 호출하면 사용한다. 발견한 문제를 자동으로 고치지 않는다 — 축별로 수정안을 제시하고 승인받는다. 깨진 링크의 대체 후보가 여러 개면 임의로 고르지 말고 사용자에게 확인한다.
---

# wiki-lint — 5축 건강검진

## 목적

위키는 방치하면 조용히 썩는다. 링크가 깨지고, 아무도 안 읽는 고아 페이지가 쌓이고, 절차 문서가 낡는다.
이 스킬은 그걸 **주기적으로 드러내는** 장치다. 고치는 것은 승인 후에만 한다.

## 핵심 불변 원칙

1. **자동 수정하지 않는다.** 축별로 제안 → 승인 → 적용.
2. `sources/` 는 검사 대상이 아니다. 불변 원본에 schema 를 요구하는 건 규약 위반이다.
3. `log/` 은 prepend-only 이므로 stale·고아 검사 대상이 아니다.
4. 검진 결과는 전역 `log/decisions.md` 에 `lint` type 으로 prepend 한다 (검진했다는 사실도 기록이다).

## 5축

| 축 | 무엇을 | 왜 중요한가 | 담당 |
| --- | --- | --- | --- |
| 1. 고아 문서 | 아무 페이지에서도 링크되지 않는 페이지 | 진입 경로가 없으면 6개월 뒤 존재 자체를 모른다 | `lint_vault.py` |
| 2. 깨진 링크 | `[[대상]]` 이 실제 파일과 매칭 안 됨 | Obsidian 에서 클릭이 죽는다. 오타·이름 변경이 원인 | `lint_vault.py` |
| 3. log 모순 | ADR 본문 `status` ↔ `decisions.md` 요약 불일치, ADR 번호 중복·빈자리 | 결정의 최신 상태를 신뢰할 수 없게 된다 | **LLM 직접** |
| 4. stale | `updated` 가 180일 이상 지난 페이지 | 낡은 문서를 근거로 답하면 틀린 답이 나온다 | `lint_vault.py` |
| 5. schema 위반 | frontmatter 누락, 타입 오류, Takeaway callout 누락, 동명 파일 | 규약이 깨진 페이지는 다른 스킬이 처리하지 못한다 | `lint_vault.py` |

**축 3만 LLM 이 직접 하는 이유**: "본문은 `superseded` 인데 요약은 아직 유효한 것처럼 쓰여 있다"는
문자열 비교로 판정할 수 없다. 의미를 읽어야 한다.

## 워크플로우

```
[1] lint_vault.py 실행 (축 1·2·4·5)
     │
[2] LLM 이 log/ADR/ + decisions.md 를 읽어 축 3 판정
     │
[3] 고정 포맷 리포트 작성
     │
[4] 축별 수정 제안 → 승인 → 적용
     │
[5] 전역 log/decisions.md 에 lint entry prepend
```

### Step 1 — 기계 검사

```bash
python3 "${CLAUDE_PLUGIN_ROOT}/skills/wiki-lint/scripts/lint_vault.py" --json
```

`--vault <path>` 로 경로를 직접 줄 수도 있다. 둘 다 없으면 `VAULT_ROOT` 를 쓰고, 그것도 없으면
exit 2 로 종료하며 `/hch16:init` 을 안내한다.

`EXTRA_EXCLUDE_DIRS` 로 vault 루트의 비-위키 폴더(첨부파일, 템플릿 등)를 추가 제외할 수 있다.

```bash
EXTRA_EXCLUDE_DIRS="attachments,templates" python3 .../lint_vault.py --json
```

### Step 2 — 축 3 (LLM 직접)

`log/ADR/*.md` 와 `log/decisions.md`(+ 프로젝트 `decisions.md`)를 읽고 확인한다.

1. **status 모순** — ADR 본문이 `superseded` / `deprecated` 인데 `decisions.md` 요약이 여전히
   현행처럼 서술되어 있는가? `superseded` 인데 `superseded_by` 가 비어 있는가?
2. **번호 중복** — 같은 `ADR-####` 가 둘 이상인가?
3. **번호 빈자리** — 0001~최대 번호 사이에 빠진 번호가 있는가? (삭제 흔적일 수 있으므로 보고만 한다)
4. **링크 누락** — `decisions.md` 의 `adr` entry 에 `[[ADR-####-...]]` 링크가 있는가?

### Step 3 — 리포트 (고정 레이아웃)

**줄글 요약을 쓰지 않는다.** 아래 형태를 그대로 쓴다.

```markdown
# 위키 건강검진 — YYYY-MM-DD

## 요약

| 축 | S | W | I |
| --- | ---: | ---: | ---: |
| 1. 고아 문서 | 0 | 3 | 1 |
| 2. 깨진 링크 | 2 | 1 | 0 |
| 3. log 모순 | 1 | 0 | 0 |
| 4. stale | 0 | 5 | 2 |
| 5. schema 위반 | 1 | 2 | 0 |
| **합계** | **4** | **11** | **3** |

## 1. 고아 문서
- [W] wiki/<p>/재시도 백오프.md: 유입 링크 0개 (created 2026-01-02, 42일 경과)

## 2. 깨진 링크
- [S] wiki/<p>/세션 관리.md: [[Redis 캐시]] → 대상 없음. 근접 후보: 「Redis 캐싱」(거리 2), 「Redis」(거리 5)

## 3. log 모순
- [S] log/ADR/ADR-0007-kafka-broker.md: status=superseded 이나 decisions.md 요약은 현행으로 서술됨

## 4. stale
- [W] wiki/<p>/배포 절차.md: updated 2025-06-10 (259일 경과, type=runbook)

## 5. schema 위반
- [S] wiki/<p>/신규 페이지.md: 핵심 Takeaway callout 없음

## 자동 수정 제안 (승인 필요)

### 축 2 — 깨진 링크 1건
  wiki/<p>/세션 관리.md
  - [[Redis 캐시]]
  + [[Redis 캐싱]]        # 거리 2, 후보 2개 중 선택 → 확인 필요

### 축 4 — stale 5건
  updated 만 갱신하는 것은 의미가 없으므로, 내용 확인 후 갱신할 페이지를 골라주세요.
```

등급은 `references/severity-matrix.md` 참고 (S=심각 / W=경고 / I=정보).

### Step 4 — 수정 적용

**축별로** 승인받는다. "전부 고쳐"는 사용자가 명시적으로 말했을 때만.

깨진 링크의 근접 후보가 **2개 이상이면 자동 치환하지 않는다.** 후보와 거리를 보여주고 고르게 한다.
거리 1 이하의 단독 후보만 "오타로 보임"으로 제안한다.

### Step 5 — 기록

전역 `log/decisions.md` 에 prepend:

```markdown
## [2026-02-14] lint | 위키 건강검진 (S 4 / W 11 / I 3)

**배경**: 정기 점검.
**결론**: 깨진 링크 2건 수정, stale 5건은 다음 회차로 미룸.
**수정된 페이지**: [[세션 관리]], [[결제 게이트웨이]]
**요약**: 고아 3건은 _MOC 에 연결해 해소. ADR-0007 status 모순은 별도 확인 필요.
```

## 참고 자료

- `references/severity-matrix.md` — 축 × 세부 유형별 S/W/I 등급 표. 등급이 헷갈릴 때만 연다.
  **첫 호출에 미리 읽지 말 것.**

## 실패 모드

1. **깨진 링크 후보가 여러 개인데 자동으로 치환한다** — 잘못 이은 링크는 깨진 링크보다 나쁘다.
   조용히 틀린 곳을 가리키기 때문이다. 2개 이상이면 반드시 묻는다.
2. **`sources/` 를 schema 검사 대상에 넣는다** — sources 는 불변 원본이다. frontmatter 도 Takeaway 도
   요구 대상이 아니다. 여기에 경고가 뜨면 그건 lint 의 버그다.
3. **stale 을 무조건 경고로 올린다** — `insight` 중 원칙·멘탈모델 성격은 오래돼도 유효하다(I 로 강등).
   반대로 `runbook` 은 90일만 지나도 위험하다(S 로 승격). 타입별로 다르게 본다.
4. **한 번에 전부 수정한다** — 축별 승인이 기본이다. 5축을 한 번에 고치면 무엇이 왜 바뀌었는지 아무도 모른다.
5. **`mcp-obsidian` 에만 의존한다** — MCP 가 없는 환경에서 그냥 실패하면 안 된다.
   `lint_vault.py` + Read/grep/find 폴백으로 항상 동작해야 한다.

## 유틸 스크립트

- `scripts/lint_vault.py` — 축 1·2·4·5 기계 검사.
  옵션: `--vault <path>` `--json`. 환경변수: `VAULT_ROOT`(필수 폴백), `EXTRA_EXCLUDE_DIRS`(선택).
  `VAULT_ROOT` 도 `--vault` 도 없으면 exit 2.
