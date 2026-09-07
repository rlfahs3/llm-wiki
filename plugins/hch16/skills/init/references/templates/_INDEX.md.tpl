---
type: project
tags: [index]
source: "-"
created: {{TODAY}}
updated: {{TODAY}}
---

# {{VAULT_LABEL}} — 전역 진입점

> [!important] 핵심 Takeaway ({{USER_PERSPECTIVE}})
> 여기서 시작한다. 프로젝트는 아래 표에서, 프로젝트에 속하지 않는 자료는 전역 sources/log 에서 찾는다.

## 프로젝트

| 프로젝트 | MOC | 설명 |
| --- | --- | --- |
| {{FIRST_PROJECT}} | [[{{FIRST_PROJECT}}/_MOC]] | (설명을 채우세요) |

## 전역 sources (불변 원본)

- `sources/회의록/` — 회의록 원본
- `sources/외부문서/` — 아티클, 스펙, 벤더 문서
- `sources/incidents/` — 장애 리포트 원본

## 전역 log (역시간순)

- [[decisions]] — 결정 / ADR 요약
- [[incidents]] — 장애
- [[deployments]] — 배포
- [[history]] — 학습·조사 기록
- `log/ADR/` — ADR 본문

## 사용 팁

- 자료를 넣을 때: `/hch16:knowledge-ingest`
- 결정만 남길 때: `/hch16:knowledge-ingest` 에 "log 에만 남겨줘"
- 배포 후: `/hch16:ship`
- 주기적으로: `/hch16:wiki-lint`
- 규칙이 궁금하면: [[CLAUDE]]
