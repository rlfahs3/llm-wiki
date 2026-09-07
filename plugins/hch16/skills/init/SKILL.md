---
name: init
description: 개인 지식 위키(Obsidian vault)를 스키마 v3(sources/log/wiki 3계층) 구조로 처음 한 번 부트스트랩한다. 폴더 트리·운영 규칙 문서(CLAUDE.md)·전역 진입점(_INDEX.md)·log 4종·첫 프로젝트 MOC 를 생성하고 ~/.claude/CLAUDE.md 에 @include 3줄을 추가한다. 사용자가 "vault 만들어줘", "vault 초기화", "init 해줘", "wiki 부트스트랩", "위키 처음 설정", "지식 위키 세팅", "LLM Wiki 시작" 같이 말하거나 /hch16:init 을 호출하면 사용한다. 이미 vault 가 있는 상태에서 "구조 다시 만들어줘"라고 하면 멱등 재실행이므로 그대로 진행해도 되지만, VAULT_ROOT 가 없거나 어느 경로를 vault 로 쓸지 모호하면 절대 추측하지 말고 사용자에게 확인한다.
---

# init — vault 부트스트랩 (1회성)

## 목적

빈 디렉토리를 **위키 스키마 v3** 를 따르는 vault 로 만든다. 이후 `knowledge-ingest` / `ship` / `wiki-lint`
는 전부 여기서 만들어진 구조와 `CLAUDE.md` 규칙을 전제로 동작한다. 이 스킬은 **구조를 만드는 1회성 작업**이며,
자료를 넣는 일은 하지 않는다.

## 핵심 불변 원칙 (생성물이 지켜야 하는 규약)

1. `sources/` 는 SOT 이며 **불변**이다. 오류·누락은 `wiki/` 에서 보강·반박하고, 갱신이 필요하면 sources 에
   **새 파일**을 추가한다. 원본을 편집하면 "언제든 원본으로 되돌아갈 수 있다"는 전제가 무너져 오염이 발생해도
   복구가 불가능해진다.
2. `log/` 은 **역시간순 prepend-only**. 기존 entry 를 수정·삭제하지 않는다 (정정은 새 entry 로).
3. `wiki/<프로젝트>/` 의 폴더명은 IDE 프로젝트 폴더명(`~/PycharmProjects/<name>`)과 **일치**시킨다.
4. **동명 파일 금지.** Obsidian 은 `[[파일명]]` 으로 링크를 해석하므로 vault 전역에 같은 파일명이 둘 있으면
   링크가 깨진다.
5. 모든 wiki 페이지는 frontmatter + `핵심 Takeaway` callout + 본문 + "관련 페이지" 를 갖춘다.
6. 페이지 타입은 7종(concept / tool / pattern / insight / project / trend / runbook)뿐이다.
7. log entry 는 `## [YYYY-MM-DD] <type> | <제목>` 형식이다.
8. ADR 본문은 `log/ADR/ADR-####-<slug>.md` 로 분리하고 `log/decisions.md` 에는 1줄 요약 + `[[링크]]` 만 남긴다.

## 워크플로우

```
[0] VAULT_ROOT 검증 ──(미설정)──> export 안내 후 즉시 종료
     │
[1] AskUserQuestion — 5개 입력 수집
     │
[2] scaffold_vault.py 실행 (폴더/파일 생성)
     │
[3] ~/.claude/CLAUDE.md @include 3줄 추가
     │
[4] JSON 결과 파싱
     │
[5] created/skipped 수치 보고 + 다음 단계 안내
```

### Step 0 — `VAULT_ROOT` 검증 (가장 먼저)

`VAULT_ROOT` 환경변수가 없으면 **경로를 추측하지 말고 즉시 종료**한다. `~/Documents/...`, `~/vault` 같은
후보를 스스로 고르면 사용자가 의도하지 않은 곳에 수십 개 파일이 생긴다.

안내할 내용 (사용자 셸에 맞춰 하나만):

```bash
# zsh
echo 'export VAULT_ROOT="/path/to/your/vault"' >> ~/.zshrc && source ~/.zshrc
# bash
echo 'export VAULT_ROOT="/path/to/your/vault"' >> ~/.bashrc && source ~/.bashrc
```

안내 후 "새 셸에서 `/hch16:init` 을 다시 실행해 주세요"로 마무리하고 **여기서 종료**한다.

`VAULT_ROOT` 가 이미 있으면 그 경로를 그대로 사용하고, 디렉토리에 최상위 `*.md` 가 5개 이상 있으면
"다른 용도로 쓰던 디렉토리 같은데 여기에 vault 를 만들까요?"를 한 번 확인한다.

### Step 1 — 입력 수집 (AskUserQuestion)

한 번의 AskUserQuestion 으로 아래 5개를 받는다. 임의로 채우지 않는다.

| 입력 | 필수 | 용도 |
| --- | --- | --- |
| 이름 | 필수 | `CLAUDE.md` 의 "나에 대하여" |
| 이메일 | 선택 (공란 허용) | 연락처 메모용 |
| **직무 관점 한 문구** | 필수 | 모든 페이지의 `핵심 Takeaway ({{USER_PERSPECTIVE}})` 기준 |
| 첫 프로젝트명 | 필수 | `wiki/<name>/` — IDE 폴더명과 동일해야 함 |
| vault 별칭 | 선택 (default `LLM Wiki`) | 문서 제목 |

"직무 관점"은 이 vault 의 성격을 결정하는 축이다. 예: "백엔드 서버 개발자", "데이터 분석가",
"플랫폼 인프라 엔지니어". 한 문구로 받고, 비어 있으면 다시 묻는다.

### Step 2~4 — 스캐폴딩

```bash
python3 "${CLAUDE_PLUGIN_ROOT}/skills/init/scripts/scaffold_vault.py" \
  --user-name "<이름>" \
  --user-email "<이메일 또는 생략>" \
  --user-perspective "<직무 관점>" \
  --first-project "<프로젝트명>" \
  --vault-label "<별칭>"
```

스크립트는 `VAULT_ROOT` 를 읽어 폴더·파일을 만들고, `~/.claude/CLAUDE.md` 에 `@include` 3줄을 append 한 뒤
결과를 **JSON 으로 stdout** 에 출력한다. 존재하는 파일은 **무조건 skip** 하므로 여러 번 실행해도 안전하다.

`@include` 를 건드리고 싶지 않으면 `--no-global-include` 를 붙인다.

### Step 5 — 보고

JSON 의 `dirs_created` / `files_created` / `files_skipped` / `global_include_added` / `warnings` 를 근거로
**수치**를 보고한다. 그 다음 안내:

1. Obsidian 에서 `VAULT_ROOT` 를 vault 로 열기
2. `wiki/<첫 프로젝트>/_MOC.md` 의 `pycharm_project:` 값이 실제 IDE 폴더명과 같은지 확인
3. 첫 자료는 `/hch16:knowledge-ingest` 로 넣기

## 참고 템플릿

`references/templates/` 에 7종이 있다. **첫 호출 시 전부 읽지 말 것** — 스크립트가 읽어서 치환한다.
템플릿을 손봐야 할 때만 해당 파일을 연다.

| 파일 | 생성 위치 |
| --- | --- |
| `CLAUDE.md.tpl` | `$VAULT_ROOT/CLAUDE.md` (운영 규칙 SOT) |
| `_INDEX.md.tpl` | `$VAULT_ROOT/_INDEX.md` |
| `_MOC.md.tpl` | `$VAULT_ROOT/wiki/<project>/_MOC.md` |
| `log-decisions.md.tpl` | 전역/프로젝트 `log/decisions.md` |
| `log-incidents.md.tpl` | 전역/프로젝트 `log/incidents.md` |
| `log-deployments.md.tpl` | 전역/프로젝트 `log/deployments.md` |
| `log-history.md.tpl` | 전역 `log/history.md` |

치환 키는 `{{USER_NAME}}` `{{USER_EMAIL}}` `{{USER_PERSPECTIVE}}` `{{FIRST_PROJECT}}` `{{VAULT_LABEL}}`
`{{VAULT_ROOT}}` `{{TODAY}}` `{{LOG_SCOPE}}` 이며 **단순 문자열 치환**이다 (템플릿 엔진 없음).

## 실패 모드

1. **`VAULT_ROOT` 미설정인데 경로를 추측한다** — 절대 금지. Step 0 에서 안내 후 종료한다.
2. **다른 용도의 디렉토리에 그대로 쏟아붓는다** — 최상위 `*.md` 5개 이상이면 진행 전에 반드시 재확인한다.
3. **재실행을 "실패"로 보고한다** — 전부 skip 되는 것이 정상 동작(멱등)이다. "이미 구성됨"으로 보고한다.
4. **예전 vault 를 가리키는 `@include` 라인을 자동으로 지운다** — 금지. 발견하면 사용자에게 보여주고
   "지울까요 / 둘 다 둘까요"를 물어 확인 후에만 처리한다.
5. **이메일이 비었다고 진행을 막는다** — 선택 항목이다. 공란이면 `-` 로 채운다.
6. **프로젝트명에 한글·공백이 있는데 그대로 만든다** — IDE 폴더명과 어긋날 위험이 크므로 한 번 재확인한다.

## 유틸 스크립트

- `scripts/scaffold_vault.py` — 폴더/파일 생성 + `@include` 추가. `VAULT_ROOT` 미설정 시 JSON 에러 + exit 2.
  옵션: `--user-name`(필수) `--user-email` `--user-perspective`(필수) `--first-project` `--vault-label`
  `--no-global-include`.
