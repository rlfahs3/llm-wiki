# path-routing — 타입 × 소속 → 저장 경로 라우팅

`$VAULT_ROOT` 기준 상대 경로로 표기한다. 개인 절대경로를 쓰지 않는다.

## 1. 소속 판단 플로차트

```
자료 입력
   │
   ├─ repo 명이 wiki/ 아래 폴더와 일치하나?  ──── yes ──> 그 프로젝트
   │        no
   ├─ 코드 경로(src/..., 서비스명)가 특정 프로젝트를 가리키나? ── yes ──> 그 프로젝트
   │        no
   ├─ 사용자가 프로젝트를 명시했나?  ──────────── yes ──> 그 프로젝트
   │        no
   ├─ 특정 프로젝트와 무관한 일반 지식인가? ───── yes ──> 전역 (sources/ + log/)
   │        no / 애매
   └─────────────────────────> **사용자에게 질문한다. 추측하지 않는다.**
```

판단 근거는 위 셋(repo 명 / 코드 경로 / 명시적 언급)뿐이다.
"아마 이 프로젝트일 것 같다"는 근거가 아니다. 잘못 넣은 페이지는 나중에 아무도 찾지 못한다.

## 2. 라우팅 표

| 타입 | 소속 | sources 경로 | wiki 대상 | log 대상 | 파생 행동 |
| --- | --- | --- | --- | --- | --- |
| `pr` | 프로젝트 | `wiki/<p>/sources/YYYY-MM-DD_<slug>.md` | 영향받는 기존 페이지 갱신 (신규는 최소화) | `wiki/<p>/log/deployments.md` (`deployment`) 또는 `decisions.md` (`decision`) | `_MOC` 최근 활동 1줄 |
| `pr` | 전역 | `sources/외부문서/YYYY-MM-DD_<slug>.md` | 해당 개념 페이지 | `log/history.md` (`learning`) | — |
| `incident` | 프로젝트 | `wiki/<p>/sources/YYYY-MM-DD_<slug>.md` | 원인 개념 페이지 + `runbook` 페이지 | `wiki/<p>/log/incidents.md` (`incident`) | 재발 방지 절차를 `runbook` 으로 남길지 판단 |
| `incident` | 전역 | `sources/incidents/YYYY-MM-DD_<slug>.md` | 개념/패턴 페이지 | `log/incidents.md` (`incident`) | — |
| `adr` | 프로젝트 | `wiki/<p>/sources/YYYY-MM-DD_<slug>.md` (원문이 있을 때만) | 결정이 바꾼 개념 페이지 갱신 | 본문 `log/ADR/ADR-####-<slug>.md` + `wiki/<p>/log/decisions.md` 에 1줄 요약 + `[[링크]]` (`adr`) | ADR 번호는 `next_adr_number.sh` 로 발급 |
| `adr` | 전역 | `sources/외부문서/` | 개념 페이지 | 본문 `log/ADR/` + `log/decisions.md` 1줄 (`adr`) | 동일 |
| `meeting` | 프로젝트 | `wiki/<p>/sources/YYYY-MM-DD_<slug>.md` | 논의된 주제 페이지들 | 결정 있으면 `wiki/<p>/log/decisions.md`, 없으면 `log/history.md` | 액션아이템은 결론에 명시 |
| `meeting` | 전역 | `sources/회의록/YYYY-MM-DD_<slug>.md` | 관련 개념 페이지 | `log/history.md` (`learning`) | — |

`<p>` = 프로젝트 폴더명 (= IDE 프로젝트 폴더명).

## 3. ADR 본문은 항상 전역

프로젝트 결정이라도 **ADR 본문 파일은 전역 `log/ADR/` 에 둔다.** 번호를 전역에서 유일하게 유지하기 위해서다.
프로젝트 `log/decisions.md` 에는 1줄 요약 + `[[ADR-####-<slug>]]` 링크만 남긴다.

## 4. log type 선택

| 상황 | type | 파일 |
| --- | --- | --- |
| 설계·운영 판단 | `decision` | `decisions.md` |
| 되돌리기 어려운 구조적 결정 | `adr` | `decisions.md` (+ ADR 본문 분리) |
| 장애·사고 | `incident` | `incidents.md` |
| 프로덕션 배포 | `deployment` | `deployments.md` |
| 학습·조사·읽은 자료 | `learning` | `history.md` (전역만) |
| 위키 건강검진 결과 | `lint` | 전역 `decisions.md` |

`history.md` 는 전역에만 있다. 프로젝트 log 는 decisions / incidents / deployments 3종뿐이다.

## 5. 파일명 규칙

- sources: `YYYY-MM-DD_<slug>.md` — 날짜는 **자료가 생성된 날**(PR merge 일, 회의일, 장애 발생일)이지
  적재한 날이 아니다.
- wiki 페이지: `<사람이 읽는 제목>.md` — 날짜 접두사 없음. vault 전역에서 유일해야 한다.
- ADR: `ADR-####-<slug>.md`

## 6. 하지 말 것

- `raw/` 폴더를 만들지 않는다. v3 에서 `sources/` 로 바뀌었다.
- `wiki/` 아래에 없는 프로젝트 폴더를 임의로 만들지 않는다. 새 프로젝트는 사용자에게 확인 후 만든다.
- 전역 `log/history.md` 를 프로젝트 폴더에 복제하지 않는다.
