# {{VAULT_LABEL}} — 운영 규칙 (스키마 v3)

> 이 문서는 이 vault 의 **Single Source of Truth** 다.
> `/hch16:knowledge-ingest`, `/hch16:ship`, `/hch16:wiki-lint` 는 전부 이 문서의 규칙을 코드화한 집행기다.
> 규칙을 바꾸려면 스킬이 아니라 **이 문서를 먼저** 고친다.

생성일: {{TODAY}} · vault 경로: `{{VAULT_ROOT}}`

---

## 1. 나에 대하여

| 항목 | 값 |
| --- | --- |
| 이름 | {{USER_NAME}} |
| 이메일 | {{USER_EMAIL}} |
| 관점 | **{{USER_PERSPECTIVE}}** |

이 vault 의 모든 페이지는 위 **관점**을 기준으로 정리된다.
같은 자료라도 "{{USER_PERSPECTIVE}} 에게 무엇이 남는가"가 요약의 축이다.
그래서 모든 페이지 최상단의 Takeaway callout 제목이 `핵심 Takeaway ({{USER_PERSPECTIVE}})` 이다.

---

## 2. sources = SOT, 그리고 그 근거

`sources/` 에 들어간 파일은 **불변**이다. LLM 이든 사람이든 **편집하지 않는다.**

- 오탈자도 고치지 않는다.
- 요약해서 줄이지 않는다.
- 순서를 재정렬하지 않는다.
- 내용이 틀렸어도 원본에서 고치지 않는다.

### 왜 이렇게까지 하는가

원본을 한 번이라도 편집하면 **"언제든 원본으로 되돌아갈 수 있다"는 전제가 무너진다.**
위키(`wiki/`)는 LLM 이 반복적으로 요약·병합하며 만드는 파생물이라, 오염(잘못된 요약, 환각, 과잉 일반화)이
언젠가는 반드시 섞인다. 그때 복구의 기준점이 되는 게 `sources/` 다.
원본까지 LLM 이 만진 vault 는 **오염을 발견해도 복구할 수 없다.**

### 그럼 원본이 틀렸을 땐

1. `wiki/` 페이지에서 **반박·보강**한다. (예: "sources 의 A 기술은 2024-05 기준이며 현재는 B 다. 근거: …")
2. 갱신된 원본이 생겼다면 sources 에 **새 파일**을 추가한다. 기존 파일은 그대로 둔다.
3. 무엇이 바뀌었는지 `log/` 에 남긴다.

---

## 3. 폴더 구조

```
{{VAULT_ROOT}}/
├── CLAUDE.md                    ← 이 문서 (운영 규칙 SOT)
├── _INDEX.md                    ← 전역 진입점
├── sources/                     ← 사람이 넣은 불변 원본
│   ├── 회의록/
│   ├── 외부문서/
│   └── incidents/
├── log/                         ← 전역 로그 (역시간순 prepend-only)
│   ├── decisions.md
│   ├── incidents.md
│   ├── deployments.md
│   ├── history.md
│   └── ADR/
│       └── ADR-0001-<slug>.md
└── wiki/                        ← LLM 이 정리하는 지식 계층
    └── {{FIRST_PROJECT}}/
        ├── _MOC.md              ← 프로젝트 진입점
        ├── sources/             ← 이 프로젝트에 한정된 원본
        ├── log/
        │   ├── decisions.md
        │   ├── incidents.md
        │   └── deployments.md
        └── <페이지>.md
```

### 3계층의 역할 분담

| 계층 | 누가 쓰나 | 수정 | 성격 |
| --- | --- | --- | --- |
| `sources/` | 사람 | **불변** | 원본. 사실의 기준점 |
| `log/` | 스킬 | **prepend-only** | 시간축. "언제 무엇을 왜" |
| `wiki/` | 스킬 | 자유롭게 갱신 | 주제축. 현재 시점의 정리된 이해 |

`log` 는 시간축, `wiki` 는 주제축이다. 같은 사건이 양쪽에 다른 모양으로 남는 건 중복이 아니라 설계다.

### 프로젝트 폴더명 규약

`wiki/<프로젝트>/` 의 폴더명은 **IDE 프로젝트 폴더명(`~/PycharmProjects/<name>`)과 정확히 일치**시킨다.
`/hch16:ship` 이 git 저장소 이름으로 위키 폴더를 찾기 때문에, 어긋나면 배포 동기화가 대상을 못 찾는다.

---

## 4. 페이지 타입 (7종 고정)

새 타입을 만들지 않는다. 애매하면 아래 표에서 가장 가까운 것을 고른다.

| type | 무엇을 담나 | 예 |
| --- | --- | --- |
| `concept` | 개념·이론·용어의 이해 | 격리 수준, CAP 정리 |
| `tool` | 특정 도구/라이브러리/서비스 | Redis, Airflow, gh CLI |
| `pattern` | 반복 적용 가능한 설계·구현 패턴 | Outbox 패턴, 재시도 백오프 |
| `insight` | 경험에서 나온 판단·원칙·멘탈모델 | "지표는 정의부터 합의한다" |
| `project` | 프로젝트 자체의 개요 (= `_MOC.md`) | {{FIRST_PROJECT}} |
| `trend` | 시장·기술 동향, 시간이 지나면 낡는 것 | 2026 LLM 서빙 동향 |
| `runbook` | 장애 대응·운영 절차. 따라 하면 되는 것 | 배치 실패 시 재처리 절차 |

`runbook` 은 낡으면 사고로 직결되므로 `wiki-lint` 가 **90일**만 지나도 심각(S)으로 본다.
`insight` 중 원칙·멘탈모델 성격은 오래돼도 유효하므로 stale 판정에서 완화된다.

---

## 5. 페이지 형식

모든 `wiki/` 페이지는 아래 4요소를 갖춘다. 하나라도 빠지면 `wiki-lint` 가 schema 위반으로 잡는다.

````markdown
---
type: concept
tags: [백엔드, 데이터베이스]
source: "[[2026-01-15_결제-장애-회고]]"
created: 2026-01-15
updated: 2026-02-03
---

# 트랜잭션 격리 수준

> [!important] 핵심 Takeaway ({{USER_PERSPECTIVE}})
> 한두 문장. "그래서 나는 무엇을 하면 되는가"까지 적는다.

## 본문
...

## 관련 페이지
- [[낙관적 락]]
- [[{{FIRST_PROJECT}}/_MOC]]
````

| 요소 | 규칙 |
| --- | --- |
| frontmatter | `type` `tags` `source` `created` `updated` 5개 필수. 날짜는 `YYYY-MM-DD` |
| Takeaway callout | `> [!important] 핵심 Takeaway ({{USER_PERSPECTIVE}})` — 문구 고정 |
| 본문 | 자유. 단 근거(어느 sources 에서 왔는지)를 남긴다 |
| 관련 페이지 | 최소 1개 이상. 고립된 페이지는 6개월 뒤 못 찾는다 |

### 동명 파일 금지

Obsidian 은 `[[파일명]]` 을 vault 전역에서 해석한다. 같은 이름의 파일이 둘이면 링크가 어디로 갈지
보장되지 않는다. **새 페이지를 만들기 전에 vault 전역 중복 체크를 반드시 한다.**

```bash
find "$VAULT_ROOT" -type f -name "<slug>.md" -not -path "*/.git/*"
```

### 페이지 갱신 시

내용이 바뀌면 `updated` 를 **반드시** 오늘 날짜로 갱신한다. 이 값이 stale 판정의 유일한 근거다.

---

## 6. `_MOC.md` 규약

프로젝트당 하나. `type: project` 이며 `pycharm_project:` 필드로 IDE 폴더명을 명시한다.

- **최근 활동**: 최신 5건만 유지한다. 6번째가 생기면 가장 오래된 것을 지운다.
  (지운 내용은 `log/` 에 이미 영구 보존되어 있으므로 손실이 아니다.)
- **관련 페이지**: 이 프로젝트의 주요 페이지 목록. 페이지가 늘면 여기부터 갱신한다.
- 세션 시작 시 `@include` 로 자동 로드되므로, 여기 없는 정보는 LLM 이 모른다고 생각하고 관리한다.

---

## 7. 운영 방법 4가지

| 하고 싶은 일 | 커맨드 | 무엇이 일어나나 |
| --- | --- | --- |
| 자료를 위키에 넣기 | `/hch16:knowledge-ingest` | sources 저장 → wiki 병합 → log prepend |
| 결정/사건만 기록 | `/hch16:knowledge-ingest` (Query 모드) | log 만 prepend |
| 배포 내용 동기화 | `/hch16:ship` | git diff → 영향 페이지 갱신 → deployments log |
| 위키 건강검진 | `/hch16:wiki-lint` | 5축 점검 → 리포트 → log prepend |

원칙: **위키를 손으로 직접 고치지 않는다.** 스킬을 통하면 log 가 함께 남고, 손으로 고치면 남지 않는다.
`sources/` 에 원본을 넣는 것만 사람이 직접 한다.

---

## 8. log entry 형식

전역 `log/*.md` 와 프로젝트 `wiki/<project>/log/*.md` 모두 동일한 형식을 쓴다.
**최신이 맨 위**(prepend). 기존 entry 는 수정·삭제하지 않는다. 정정도 새 entry 로 남긴다.

```markdown
## [YYYY-MM-DD] decision | 세션 스토리지를 Redis 로 전환

**배경**: 인스턴스 확장 시 세션이 유실됨.
**결론**: Redis 로 전환. TTL 30분.
**수정된 페이지**: [[세션 관리]], [[{{FIRST_PROJECT}}/_MOC]]
**수정된 파일**: `src/auth/session.py`
**요약**: 로컬 메모리 세션 → Redis. 배포 후 유실 0건.
```

### log type (6종)

| type | 쓰이는 곳 | 언제 |
| --- | --- | --- |
| `decision` | `decisions.md` | 설계·운영상의 판단 |
| `adr` | `decisions.md` | 되돌리기 어려운 구조적 결정 (본문은 ADR 파일로 분리) |
| `incident` | `incidents.md` | 장애·사고 |
| `deployment` | `deployments.md` | 프로덕션 배포 |
| `learning` | `history.md` | 학습·조사·읽은 자료 |
| `lint` | `decisions.md` (전역) | `wiki-lint` 검진 결과 |

### ADR 규약

되돌리기 어려운 결정은 **본문을 반드시 분리**한다.

- 본문: `log/ADR/ADR-####-<slug>.md` (번호는 4자리 zero-pad, 전역에서 유일)
- `log/decisions.md` 에는 **1줄 요약 + `[[ADR-0007-redis-session]]` 링크**만 남긴다

번호는 추측하지 말고 실제 디렉토리를 확인해서 매긴다.

```bash
ls "$VAULT_ROOT/log/ADR/"
```

---

## 9. 환경변수

| 변수 | 필수 | 용도 |
| --- | --- | --- |
| `VAULT_ROOT` | 필수 | vault 절대경로. 미설정이면 스킬은 추측하지 않고 종료한다 |
| `EXTRA_EXCLUDE_DIRS` | 선택 | `wiki-lint` 가 무시할 vault 루트 폴더 (콤마 구분) |

`@include` 는 환경변수를 확장하지 않으므로 `~/.claude/CLAUDE.md` 에는 절대경로가 박혀 있다.
vault 를 옮기면 `~/.claude/CLAUDE.md` 의 `@` 라인 3줄을 직접 고쳐야 한다.
