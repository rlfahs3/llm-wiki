# 실행 예시 — 4타입

> [!warning] 이 문서의 프로젝트명·repo 명·경로는 **작성자 환경 기준의 예시**다.
> 그대로 쓰지 말고 본인 vault 의 실제 프로젝트명으로 대입해서 읽는다.
> 예시에 나온 프로젝트가 본인 vault 에 없다면, 없는 것이 정상이다.

예시에서는 프로젝트 폴더명을 `order-api` 로 가정한다.

---

## 1. `pr` — GitHub PR 적재 (Full)

**입력**: `https://github.com/<org>/order-api/pull/412` 를 붙여넣음

```bash
gh pr view https://github.com/<org>/order-api/pull/412 \
  --json title,body,author,mergedAt,state,url,commits,files
```

| 단계 | 결과 |
| --- | --- |
| [2] 분류 | `pr` |
| [3] 소속 | repo 명 `order-api` → `wiki/order-api/` |
| [4] sources | `wiki/order-api/sources/2026-01-15_pr-412-redis-session.md` (PR 본문 + 파일 목록 원문 그대로) |
| [5] wiki | `wiki/order-api/세션 관리.md` **갱신** — 기존 "로컬 메모리 세션" 서술과 모순되므로 논리 강화 |
| [6] MOC | 최근 활동 1줄 prepend |
| [7] log | `wiki/order-api/log/deployments.md` |

논리 강화 예 (본문에 남기는 문장):

> 이전에는 세션을 애플리케이션 로컬 메모리에 보관했으나, 2026-01-15 PR#412 에서 Redis 로 전환되었다.
> 근거: 인스턴스 스케일아웃 시 세션 유실이 재현됨 (`sources/2026-01-15_pr-412-redis-session.md`).

log entry:

```markdown
## [2026-01-15] deployment | 세션 저장소를 Redis 로 전환 (PR#412)

**배경**: 인스턴스 4대로 확장한 뒤 배포마다 세션 유실 신고 발생.
**결론**: 로컬 메모리 → Redis (TTL 30분). PR#412, merge commit `a1b2c3d`.
**수정된 페이지**: [[세션 관리]]
**수정된 파일**: `src/auth/session.py`, `config/redis.yaml`
**요약**: 스케일아웃 환경에서 세션 유실 0건 확인.
```

---

## 2. `incident` — 장애 리포트 적재 (Full)

**입력**: 장애 리포트 텍스트 붙여넣기 → **출처를 먼저 확인**한다 ("어디서 나온 리포트인가요?")

| 단계 | 결과 |
| --- | --- |
| [2] 분류 | `incident` (키워드: 5xx, 롤백, RCA) |
| [3] 소속 | 코드 경로 `src/payment/` → `wiki/order-api/` |
| [4] sources | `wiki/order-api/sources/2026-02-03_결제-타임아웃-장애.md` (**원문 그대로**) |
| [5] wiki | `결제 게이트웨이.md` 갱신 + `결제 타임아웃 대응.md` 신규(`type: runbook`) |
| [7] log | `wiki/order-api/log/incidents.md` |

신규 페이지이므로 만들기 전에:

```bash
"${CLAUDE_PLUGIN_ROOT}/skills/knowledge-ingest/scripts/check_duplicate_slug.sh" "결제 타임아웃 대응"
```

`runbook` 은 낡으면 사고로 직결되므로 lint 가 90일 기준으로 본다. 작성 시 `updated` 를 정확히 남긴다.

---

## 3. `adr` — 구조적 결정 (Full)

**입력**: "메시지 브로커를 Kafka 로 가기로 했어. 대안은 RabbitMQ 였고..."

```bash
"${CLAUDE_PLUGIN_ROOT}/skills/knowledge-ingest/scripts/next_adr_number.sh"
# -> 0007
```

| 단계 | 결과 |
| --- | --- |
| [4] sources | 원문이 없으면 생략 가능 (대화가 원본이면 그 내용을 sources 에 남길지 사용자에게 확인) |
| [5] wiki | `메시지 브로커.md` 갱신 |
| [7] log | 본문 `log/ADR/ADR-0007-kafka-broker.md` + `wiki/order-api/log/decisions.md` 1줄 |

`decisions.md` 에 들어가는 것은 **요약 + 링크뿐**이다:

```markdown
## [2026-02-10] adr | 메시지 브로커로 Kafka 채택

**배경**: 이벤트 재처리와 순서 보장이 필요.
**결론**: Kafka 채택 (RabbitMQ 기각: 파티션 단위 순서 보장 부재). 본문 → [[ADR-0007-kafka-broker]]
**수정된 페이지**: [[메시지 브로커]]
**요약**: 되돌리기 비용이 크므로 ADR 로 분리. 검증 지표는 재처리 성공률.
```

---

## 4. `meeting` — 회의록 정리 (Full)

**입력**: 회의록 URL(사내 문서 MCP) 또는 텍스트

| 단계 | 결과 |
| --- | --- |
| [3] 소속 | 여러 프로젝트가 섞이면 → **묻는다.** 임의로 한 곳에 몰아넣지 않는다 |
| [4] sources | 전역이면 `sources/회의록/2026-02-12_주간-플랫폼-싱크.md` |
| [5] wiki | 논의된 주제별 페이지에 분산 반영 |
| [7] log | 결정이 있으면 `decisions.md`, 없으면 전역 `log/history.md` (`learning`) |

---

## 5. Query 모드 — log 만 남기기

**입력**: "배치 재처리 기준을 3회 → 5회로 바꿨어. log 에만 남겨줘."

[2] → [3] → [7] → [8] 만 수행한다.

```markdown
## [2026-02-14] decision | 배치 재처리 횟수 3 → 5

**배경**: 외부 API 순단이 평균 4회차에 회복되는 패턴이 반복됨.
**결론**: 재처리 상한 5회. 백오프는 기존 유지.
**요약**: 3회 상한에서 실패 처리되던 건의 대부분이 4~5회차에 성공.
```

- `수정된 파일` 줄 **없음** (Query 모드)
- 관련 위키 페이지가 없으므로 `수정된 페이지` 줄 **자체를 삭제** (`-` 로 채우지 않는다)
- `배경` 한 줄이 "왜"를 담고 있어 반년 뒤 복원 가능하다. 이 줄을 빼면 안 된다.
