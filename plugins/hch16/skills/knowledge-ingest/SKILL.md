---
name: knowledge-ingest
description: 자료(PR, 회의록, 장애 리포트, 외부 문서, 결정 사항)를 개인 지식 위키에 sources/wiki/log 3계층으로 적재한다. 원본을 sources 에 불변 보관하고, wiki 페이지를 병합·강화하고, log 에 역시간순으로 prepend 한다. 사용자가 "이거 위키에 넣어줘", "PR 위키 적재", "인시던트 기록", "장애 기록해줘", "ADR 만들어줘", "회의록 정리해서 위키에", "이 문서 정리해줘" 라고 하거나 GitHub PR URL·회의록 텍스트·장애 리포트를 붙여넣으면 Full 모드로 사용한다. "이거 log에 남겨줘", "결정 남겨줘", "deployment log 남겨줘" 처럼 기록만 원하면 sources/wiki 를 건너뛰고 log 만 prepend 하는 Query 모드로 동작한다. 슬래시 호출은 /hch16:knowledge-ingest. 어느 모드인지, 어느 프로젝트 소속인지 모호하면 추측하지 말고 사용자에게 한 번 확인한다.
---

# knowledge-ingest — 자료 3계층 적재

## 목적

들어온 자료를 **sources(불변 원본) → wiki(정리된 이해) → log(시간축 기록)** 3계층에 각각 알맞게 넣는다.
세 계층 중 하나라도 빠지면 반년 뒤 "왜 이렇게 됐지"에 답할 수 없다.

## 0. 두 가지 모드

| 모드 | 언제 | 무엇을 하나 | 단계 |
| --- | --- | --- | --- |
| **Full** | 원본 자료가 있을 때 (PR, 회의록, 장애 리포트, 외부 문서) | sources 저장 + wiki 병합 + log prepend | [1]~[8] |
| **Query** | 기록만 남기면 될 때 ("결정 남겨줘", "log 에만") | log prepend 만 | [2]→[3]→[7]→[8] |

**모드가 애매하면 진행하기 전에 한 번 묻는다**: "원본까지 sources 에 남기는 Full 로 갈까요, log 에만 남길까요?"
붙여넣은 원문이 있으면 대체로 Full, 사용자가 말로 결론만 얘기하면 Query 다.

## 핵심 불변 원칙

1. **`sources/` 는 편집하지 않는다.** 오탈자도, 순서도, 요약도 손대지 않는다. 원본을 편집하는 순간
   "언제든 원본으로 되돌아갈 수 있다"는 전제가 무너져 오염을 발견해도 복구할 수 없다.
   틀린 내용은 wiki 에서 반박하고, 갱신본은 sources 에 **새 파일**로 추가한다.
2. `log/` 은 **최신이 맨 위**. 기존 entry 수정·삭제 금지 (정정은 새 entry).
3. `wiki/<프로젝트>/` 폴더명 = IDE 프로젝트 폴더명.
4. **동명 파일 금지** — 새 페이지 생성 전 vault 전역 중복 체크.
5. 모든 wiki 페이지 = frontmatter + `핵심 Takeaway` callout + 본문 + "관련 페이지".
6. 페이지 타입은 7종(concept / tool / pattern / insight / project / trend / runbook)뿐.
7. log entry = `## [YYYY-MM-DD] <type> | <제목>`.
8. ADR 본문은 `log/ADR/ADR-####-<slug>.md` 로 분리, `decisions.md` 에는 1줄 요약 + 링크.

## 워크플로우 (Full 8단계)

```
[1] 입력 수집 ──> [2] 4타입 분류 ──> [3] 프로젝트 소속 판단
                                          │ (판단 불가 → 질문)
                                          ▼
[4] sources 저장 (원본 그대로) ──> [5] wiki 병합 (논리 강화)
                                          │
[6] _MOC / _INDEX 갱신 ──> [7] log prepend ──> [8] 보고
```

### Step 1 — 입력 수집

| 입력 형태 | 수집 방법 |
| --- | --- |
| GitHub PR URL | `gh pr view <url> --json title,body,author,mergedAt,state,url,commits,files` |
| Dooray / 사내 문서 URL | 해당 MCP 서버로 조회 |
| 로컬 파일 경로 | Read |
| 붙여넣은 텍스트 | 그대로 사용하되 **출처를 반드시 확인**한다 |

붙여넣기는 출처가 없으면 반년 뒤 신뢰도를 판단할 수 없다. "이거 어디서 나온 자료인가요?"를 묻는다.

### Step 2 — 4타입 분류

| 타입 | 신호 키워드 | 기본 log |
| --- | --- | --- |
| `pr` | PR URL, merge, diff, 브랜치명, 리뷰 | `deployments.md` 또는 `decisions.md` |
| `incident` | 장애, 알럿, 5xx, 롤백, postmortem, RCA | `incidents.md` |
| `adr` | 도입/전환/폐기, 대안 비교, "되돌리기 어려움" | `decisions.md` (+ ADR 본문 분리) |
| `meeting` | 회의록, 참석자, 안건, 액션아이템 | `history.md` 또는 `decisions.md` |

### Step 3 — 프로젝트 소속 판단

판단 근거는 셋뿐이다: **repo 명 / 코드 경로 / 명시적 언급**.

- 셋 중 하나로 확정되면 → `wiki/<project>/`
- 어디에도 속하지 않는 일반 지식이면 → 전역 `sources/` + `log/`
- **판단이 안 되면 추측하지 말고 묻는다.** 잘못 넣은 페이지는 나중에 아무도 못 찾는다.

상세 라우팅 표는 `references/path-routing.md` 참고.

### Step 4 — sources 저장

- 경로: `wiki/<project>/sources/` 또는 전역 `sources/{회의록,외부문서,incidents}/`
- 파일명: `YYYY-MM-DD_<slug>.md`
- 내용: **원본 그대로.** 요약·재정렬·문법 수정 금지. 메타(출처 URL, 수집일)만 상단에 덧붙인다.

### Step 5 — wiki 병합

탐색 순서: `_INDEX.md` → 해당 `_MOC.md` → 기존 페이지 후보 스캔 → 업데이트할지 새로 만들지 판단.

> 세션 시작 시 `@include` 로 이미 로드된 `_INDEX.md` / `_MOC.md` 는 **다시 Read 하지 않는다.**

| 위키 탐색 | 1순위 | 폴백 |
| --- | --- | --- |
| 페이지 검색 | `mcp-obsidian` 검색 | `grep -rl` |
| 파일 목록 | `mcp-obsidian` | `find` |
| 내용 읽기 | `mcp-obsidian` | Read |

**논리 강화 (이 스킬의 핵심)**

기존 페이지와 새 자료가 **모순되면 조용히 덮어쓰지 않는다.** 변경의 이력을 본문에 남긴다.

> 이전에는 세션을 로컬 메모리에 저장하는 것으로 알려져 있었으나, 2026-01-15 PR#412 에서 Redis 로
> 변경되었다. 근거: 인스턴스 스케일아웃 시 세션 유실이 재현됨 (`sources/2026-01-15_세션-유실.md`).

덮어쓰기만 하면 "왜 바뀌었나"가 사라지고, 다음에 같은 논의를 처음부터 다시 하게 된다.

추가로 매 병합마다:

- **교차참조 최소 1개** — "관련 페이지"에 최소 하나 연결한다.
- **역링크** — 연결한 기존 페이지에도 이번 페이지 링크를 추가한다. 단방향 링크는 고아 페이지를 만든다.
- **동명 파일 사전 체크** — 새 페이지면 `scripts/check_duplicate_slug.sh <slug>` 를 먼저 돌린다.

### Step 6 — `_MOC` / `_INDEX` 갱신

- `_MOC.md` "최근 활동"에 1줄 prepend. **최신 5건만 유지** — 6번째가 생기면 가장 오래된 줄을 지운다.
  (지워도 `log/` 에 영구 보존되어 있으므로 손실이 아니다.)
- 새 프로젝트가 생겼거나 설명이 바뀌었으면 `_INDEX.md` 의 프로젝트 표를 갱신한다.

### Step 7 — log prepend

`## [YYYY-MM-DD] <type> | <제목>` + **배경 / 결론 / 수정된 페이지 / 수정된 파일 / 요약**.
파일 **맨 위**(제목·안내문 블록 바로 아래)에 넣는다.

ADR 이면: `scripts/next_adr_number.sh` 로 번호를 받아 `log/ADR/ADR-####-<slug>.md` 를 만들고,
`decisions.md` 에는 1줄 요약 + `[[ADR-####-<slug>]]` 링크만 남긴다.

### Step 8 — 보고 (고정 포맷)

```
적재 완료 (Full)

분류      : incident / 프로젝트: <project>
sources   : wiki/<project>/sources/2026-01-15_결제-타임아웃.md (신규)
wiki      : [[결제 게이트웨이]] (갱신) · [[재시도 백오프]] (신규)
log       : wiki/<project>/log/incidents.md 에 1건 prepend
MOC       : 최근 활동 1줄 추가 (5건 유지, 1건 밀려남)
```

## Query 모드

[2] 분류 → [3] 소속 판단 → [7] log prepend → [8] 보고 로 점프한다.

- `수정된 파일` 줄은 **생략**한다 (코드 변경이 없으므로).
- 관련 페이지가 없으면 `수정된 페이지` 줄 **자체를 삭제**한다 (`-` 나 `없음`으로 채우지 않는다).
- 단, **"왜"를 최소 한 줄은 반드시 남긴다.** 결론만 있는 로그는 반년 뒤 복원 불가능하다.

## 참고 자료

`references/` 는 필요할 때만 연다. **첫 호출에 전부 읽지 말 것.**

| 파일 | 언제 읽나 |
| --- | --- |
| `path-routing.md` | 저장 경로/로그 대상이 헷갈릴 때 |
| `adr-template.md` | ADR 을 만들 때 |
| `examples.md` | 4타입 각각의 실행 예시가 필요할 때 |

## 실패 모드

1. **`sources/` 파일을 편집한다** — 오탈자 수정도 금지. 갱신은 새 파일로.
2. **동명 파일을 만든다** — 새 페이지는 반드시 `check_duplicate_slug.sh` 를 먼저 돌린다.
3. **자신 있게 추측해서 분류한다** — 신호가 없으면 묻는다. 틀린 분류는 조용히 썩는다.
4. **프로젝트명을 오기한다** — `wiki/` 아래 실제 폴더명을 확인하고 쓴다. 새로 만들지 말 것.
5. **Takeaway callout 을 빠뜨린다** — `> [!important] 핵심 Takeaway (<관점>)` 는 모든 페이지 필수.
6. **prepend 순서를 뒤집는다** — 파일 맨 아래에 append 하면 역시간순이 깨진다.
7. **ADR 번호를 중복 발급한다** — 기억이나 추측 대신 `ls "$VAULT_ROOT/log/ADR/"` 로 실제 확인 후 +1.
8. **원본을 안 남기고 요약만 저장한다** — 요약은 파생물이다. 원본 없이는 검증도 복구도 못 한다.
9. **교차참조 없이 페이지를 만든다** — 고립된 페이지는 `wiki-lint` 가 고아로 잡는다. 최소 1개 연결.
10. **구버전 용어를 쓴다** — `raw/` 는 v3 에서 `sources/` 로 바뀌었다. `raw/` 를 만들지 않는다.

## 유틸 스크립트

- `scripts/next_adr_number.sh` — `log/ADR/` 를 스캔해 다음 번호를 `%04d` 로 출력. 비어 있으면 `0001`.
- `scripts/check_duplicate_slug.sh <slug>` — vault 전역에서 `<slug>.md` 를 찾는다. 충돌하면 exit 2.

둘 다 `VAULT_ROOT` 가 없으면 즉시 실패한다.
