# llm-wiki

**개인 지식 위키(Obsidian vault)를 시간이 지나도 망가지지 않게 운영하는 Claude Code 플러그인.**
*A Claude Code plugin that keeps a personal knowledge vault from rotting over time.*

---

## 이게 뭔가

혼자 쓰는 위키는 대체로 이렇게 망가진다.

1. 자료를 넣긴 하는데 어디 넣을지 매번 다르다 → 반년 뒤 못 찾는다.
2. LLM 이 요약하면서 원본을 덮어쓴다 → 오염을 발견해도 되돌릴 수 없다.
3. 코드는 바뀌는데 위키는 안 바뀐다 → 위키를 근거로 한 답이 틀리기 시작한다.
4. 링크가 깨지고 고아 페이지가 쌓인다 → 아무도 안 본다.

이 플러그인은 그 넷을 각각 막는다. **스키마 v3** 라는 규약을 정하고, 스킬 4종이 그 규약의 집행기로 동작한다.

### 스키마 v3 — 3계층

| 계층 | 누가 쓰나 | 수정 | 성격 |
| --- | --- | --- | --- |
| `sources/` | 사람 | **불변** | 원본. 사실의 기준점 |
| `log/` | 스킬 | **prepend-only** | 시간축. "언제 무엇을 왜" |
| `wiki/` | 스킬 | 자유롭게 갱신 | 주제축. 현재 시점의 정리된 이해 |

핵심은 **`sources/` 를 절대 편집하지 않는 것**이다. `wiki/` 는 LLM 이 반복 요약하며 만드는 파생물이라
언젠가 반드시 오염된다. 그때 복구의 기준점이 `sources/` 다. 원본까지 LLM 이 만진 vault 는
오염을 발견해도 되돌릴 수 없다.

---

## 설치

### 사전 준비

- Claude Code
- Python 3.9 이상 (`python3`)
- Obsidian (`[[파일명]]` 위키링크 기준으로 설계됨)
- `gh` CLI (선택 — GitHub PR 적재에 사용)

### 1. 마켓플레이스 추가

```
/plugin marketplace add rlfahs3/llm-wiki
/plugin install hch16@llm-wiki
```

### 2. `VAULT_ROOT` 설정 (필수)

플러그인은 vault 경로를 **추측하지 않는다.** 설정하지 않으면 모든 스킬이 즉시 종료한다.

```bash
# zsh
echo 'export VAULT_ROOT="/path/to/your/vault"' >> ~/.zshrc && source ~/.zshrc
# bash
echo 'export VAULT_ROOT="/path/to/your/vault"' >> ~/.bashrc && source ~/.bashrc
```

### 3. 부트스트랩

```
/hch16:init
```

이름 / 이메일(선택) / **직무 관점 한 문구** / 첫 프로젝트명 / vault 별칭을 묻고, 구조를 만든 뒤
`~/.claude/CLAUDE.md` 에 `@include` 3줄을 추가한다. 여러 번 실행해도 기존 파일은 건드리지 않는다(멱등).

---

## 스킬 4종

| 커맨드 | 트리거 예시 | 역할 |
| --- | --- | --- |
| `/hch16:init` | "vault 만들어줘", "wiki 부트스트랩" | vault 구조·운영 규칙 문서 생성 (1회성) |
| `/hch16:knowledge-ingest` | "이거 위키에 넣어줘", "인시던트 기록", "ADR 만들어줘" | sources 저장 → wiki 병합 → log prepend |
| `/hch16:ship` | "배포했어", "main push 끝남" | git diff → 영향 페이지 갱신 → deployments log |
| `/hch16:wiki-lint` | "위키 건강검진", "링크 깨진 거 찾아줘" | 5축 점검 → 리포트 → 승인 후 수정 |

`knowledge-ingest` 는 두 모드로 동작한다. 원본 자료가 있으면 **Full**(sources+wiki+log),
"log 에만 남겨줘"면 **Query**(log 만).

---

## init 후 vault 트리

```
$VAULT_ROOT/
├── CLAUDE.md                    ← 운영 규칙 SOT
├── _INDEX.md                    ← 전역 진입점
├── sources/                     ← 사람이 넣은 불변 원본
│   ├── 회의록/
│   ├── 외부문서/
│   └── incidents/
├── log/                         ← 전역 로그 (역시간순)
│   ├── decisions.md
│   ├── incidents.md
│   ├── deployments.md
│   ├── history.md
│   └── ADR/
└── wiki/
    └── <첫 프로젝트>/
        ├── _MOC.md
        ├── sources/
        └── log/{decisions,incidents,deployments}.md
```

---

## 운영 원칙 요약

1. **`sources/` 는 불변.** 오탈자도 안 고친다. 갱신은 새 파일로, 반박은 `wiki/` 에서.
2. **`log/` 은 prepend-only.** 최신이 맨 위. 정정도 새 entry 로.
3. **`wiki/<프로젝트>/` = IDE 프로젝트 폴더명.** `ship` 이 repo 명으로 찾는다.
4. **동명 파일 금지.** Obsidian 이 `[[파일명]]` 을 vault 전역에서 해석하기 때문.
5. **모든 페이지 = frontmatter + Takeaway callout + 본문 + 관련 페이지.**
6. **페이지 타입 7종 고정**: concept / tool / pattern / insight / project / trend / runbook.
7. **ADR 본문은 `log/ADR/` 로 분리**, `decisions.md` 에는 1줄 요약 + 링크.
8. **위키를 손으로 직접 고치지 않는다.** 스킬을 통하면 log 가 남고, 손으로 고치면 안 남는다.

---

## 부록 — `--queue` 로 배포를 몰아서 처리하기

배포 직후에 위키 정리까지 하기 어렵다면, 배포 사실만 큐에 쌓아두고 나중에 처리할 수 있다.

```bash
CLAUDE_PLUGIN_ROOT=~/.claude/plugins/hch16   # 실제 설치 경로로 대체
"$CLAUDE_PLUGIN_ROOT/skills/ship/scripts/process_queue.sh" list
"$CLAUDE_PLUGIN_ROOT/skills/ship/scripts/process_queue.sh" peek
"$CLAUDE_PLUGIN_ROOT/skills/ship/scripts/process_queue.sh" dequeue
"$CLAUDE_PLUGIN_ROOT/skills/ship/scripts/process_queue.sh" purge-stale
```

큐 파일은 `~/.claude/pending_ships.json` 이다.

> **큐 N 건 = interactive 세션 N 회.** 항목마다 사람 승인이 필요한 왕복이 한 번씩 필요하다.
> 밀리기 전에 그때그때 처리하는 편이 결국 싸다.

### 큐에 자동으로 넣고 싶다면 (직접 설치)

**git hook 은 이 레포에 포함하지 않는다.** 사용자 저장소를 건드리는 물건이라 플러그인이 임의로 설치할
성질이 아니기 때문이다. 원한다면 아래를 참고해 직접 만든다.

`<repo>/.git/hooks/pre-push` (실행 권한 필요: `chmod +x`):

```bash
#!/usr/bin/env bash
set -euo pipefail
sha="$(git rev-parse HEAD)"
repo="$(git rev-parse --show-toplevel)"
python3 - "$sha" "$repo" <<'PY'
import json, os, sys, datetime, pathlib
sha, repo = sys.argv[1], sys.argv[2]
q = pathlib.Path.home() / ".claude" / "pending_ships.json"
q.parent.mkdir(parents=True, exist_ok=True)
data = json.loads(q.read_text()) if q.exists() else {"version": 1, "items": []}
data["items"].append({
    "project": os.path.basename(repo),
    "repo_path": repo,
    "sha": sha,
    "queued_at": datetime.datetime.now().isoformat(timespec="seconds"),
})
q.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n")
PY
```

SessionStart hook 으로 "밀린 배포 N건" 을 알리고 싶다면 `~/.claude/settings.json` 의 `hooks` 에
`process_queue.sh list` 를 등록한다. 자세한 형식은 Claude Code 문서를 참고한다.

---

## 환경변수

| 변수 | 필수 | 기본값 | 용도 |
| --- | --- | --- | --- |
| `VAULT_ROOT` | **필수** | 없음 (추측하지 않음) | vault 절대경로 |
| `EXTRA_EXCLUDE_DIRS` | 선택 | 없음 | `wiki-lint` 가 무시할 vault 루트 폴더 (콤마 구분) |

```bash
EXTRA_EXCLUDE_DIRS="attachments,templates" python3 .../lint_vault.py --json
```

---

## Trade-offs / 한계

정직하게 적는다. 맞지 않으면 안 쓰는 게 낫다.

| 한계 | 내용 |
| --- | --- |
| **한국어 위주** | SKILL.md·템플릿·리포트가 전부 한국어다. 영어 vault 에 쓰려면 템플릿을 갈아야 한다 |
| **Obsidian 의존** | `[[파일명]]` 위키링크와 vault 전역 이름 해석을 전제한다. Notion·Logseq·Bear 에는 그대로 안 맞는다 |
| **IDE 프로젝트명 컨벤션** | `wiki/<p>/` = git repo 명 = IDE 폴더명이라는 3자 일치를 가정한다. 이게 어긋난 환경에서는 `ship` 이 매번 물어본다 |
| **동명 파일 전면 금지** | Obsidian 링크 충돌을 피하기 위한 것이지만, 프로젝트별로 같은 이름을 쓰고 싶을 때 불편하다 |
| **사람 승인이 많다** | `ship` 은 페이지별, `wiki-lint` 는 축별로 승인을 받는다. 자동화 비율보다 정확도를 택한 설계다 |
| **vault 는 git 이 아니다** | 원격 동기화는 Obsidian Sync 등에 위임한다. 플러그인은 로컬 파일만 만진다 |
| **축 3 는 기계 검사 불가** | ADR status 모순은 LLM 판정이라 결과가 매번 완전히 동일하지는 않다 |

---

## License

MIT. 자세한 내용은 [LICENSE](LICENSE) 참고.
