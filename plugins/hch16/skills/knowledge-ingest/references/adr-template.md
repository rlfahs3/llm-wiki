# ADR 템플릿

되돌리기 어려운 구조적 결정에만 쓴다. 일반 판단은 `decisions.md` 에 `decision` type 으로 한 entry 면 충분하다.

- 본문 위치: `log/ADR/ADR-####-<slug>.md` (전역, 번호는 `next_adr_number.sh` 로 발급)
- `log/decisions.md` 에는 **1줄 요약 + `[[ADR-####-<slug>]]` 링크만** 남긴다.

## 템플릿

````markdown
---
type: insight
tags: [adr, <도메인>]
source: "[[YYYY-MM-DD_<원본-slug>]]"
created: YYYY-MM-DD
updated: YYYY-MM-DD
status: accepted
adr_number: "0007"
superseded_by: null
---

# ADR-0007: <결정 한 문장>

> [!important] 핵심 Takeaway ({{USER_PERSPECTIVE}})
> 무엇을 왜 골랐고, 그래서 앞으로 무엇이 달라지는가. 두 문장 이내.

## 맥락

어떤 상황·제약 때문에 결정이 필요했는가. 숫자와 날짜를 남긴다.
("피크 시 인스턴스 4대, 배포마다 세션 유실 신고 3~5건")

## 결정

무엇을 하기로 했는가. 단정적으로 한 문단.

## 고려한 대안

| 대안 | 장점 | 단점 | 기각 이유 |
| --- | --- | --- | --- |
| A (채택) | | | — |
| B | | | |
| C | | | |

기각 이유가 비어 있으면 ADR 로서 가치가 없다. 반년 뒤 "왜 B 를 안 썼지"를 다시 논의하게 된다.

## 결과

- 좋아지는 것:
- 나빠지는 것 / 감수하는 비용:
- 되돌리려면 드는 비용:

## 검증 계획

이 결정이 맞았는지 **무엇으로 언제 확인**할 것인가.

- 지표:
- 확인 시점:
- 실패 시 대응:

## 관련 페이지

- [[...]]
````

## status 값

| status | 의미 |
| --- | --- |
| `proposed` | 논의 중 |
| `accepted` | 채택되어 적용 중 |
| `superseded` | 다른 ADR 로 대체됨 — `superseded_by: "ADR-0012-..."` 를 반드시 채운다 |
| `deprecated` | 더 이상 유효하지 않으나 대체 ADR 은 없음 |

## 주의

- ADR 본문을 나중에 뒤집을 때도 **본문을 고쳐 쓰지 않는다.** 새 ADR 을 만들고 기존 ADR 의
  `status: superseded` + `superseded_by` 만 갱신한다. 결정의 역사가 남아야 한다.
- `decisions.md` 요약과 ADR 본문의 `status` 가 어긋나면 `/hch16:wiki-lint` 축 3(log 모순)이 잡는다.
