---
name: ship
description: 프로덕션에 배포한 코드 변경을 개인 지식 위키에 동기화한다. git log/diff 로 변경 범위를 뽑고, 영향받는 위키 페이지 후보를 찾고, 페이지별 구체적인 수정 diff 를 제안해 승인받은 것만 반영한 뒤 deployments log 에 커밋 SHA 와 함께 기록한다. 사용자가 "배포했어", "ship 해줘", "main push 끝남", "프로덕션 반영했어", "릴리즈 나갔어", "배포 내용 위키에 반영해줘" 라고 하거나 /hch16:ship 을 호출하면 사용한다. 어느 프로젝트인지, 어느 커밋 범위인지 확정할 수 없으면 임의로 넓게 잡지 말고 사용자에게 확인한다.
---

# ship — 코드 배포 → 위키 동기화

## 전제

**위키의 프로젝트 페이지는 프로덕션 코드의 정리된 snapshot 이다.**
코드가 바뀌는데 위키가 안 바뀌면 위키는 stale 해지고, stale 한 위키를 근거로 답을 만들기 시작하면
Query 신뢰도가 무너진다. 그 시점부터 위키는 자산이 아니라 부채다.

이 스킬은 그 격차를 **배포 시점마다** 좁히는 장치다.

## 핵심 불변 원칙

1. `sources/` 는 건드리지 않는다 (이 스킬은 sources 에 쓰지 않는다).
2. `log/` 은 prepend-only. **커밋 SHA 를 반드시 남긴다** — 다음 ship 의 diff 시작점이다.
3. `wiki/<프로젝트>/` 폴더명 = IDE 프로젝트 폴더명 = git repo 명.
4. 페이지를 고쳤으면 frontmatter `updated` 를 **오늘 날짜로 갱신**한다.
5. **페이지별로 승인받는다.** 일괄 적용하지 않는다.
6. vault 는 git 저장소가 아니다. 이 스킬은 **로컬 파일 수정까지만** 하고, 원격 동기화는 Obsidian Sync 에
   위임한다. vault 에서 `git commit` 을 시도하지 않는다.

## 워크플로우

```
[0] 프로젝트 · ref 범위 결정
     │
[1] git log / diff --stat / 확장자 필터 diff 수집 + 키워드 추출
     │
[2] 영향 페이지 후보 식별 (파일명 → 키워드 → 저인망)
     │
[3] 페이지별 구체 diff 제안  ← 여기서 멈추고 승인받는다
     │
[4] 승인된 것만 적용 + updated 갱신
     │
[5] deployments.md prepend (SHA 필수) + _MOC 최근 활동 1줄
     │
[6] 보고
```

### Step 0 — 프로젝트 · ref 범위

프로젝트: 현재 git repo 명 → `wiki/<repo>/` 를 찾는다. 없으면 **자의적으로 매핑하지 말고 묻는다.**

ref 범위는 아래 **4단 우선순위**로 정한다.

| 순위 | 근거 | 범위 |
| --- | --- | --- |
| 1 | `wiki/<p>/log/deployments.md` 최상단 entry 의 커밋 SHA | `<sha>..HEAD` |
| 2 | `origin/main` 이 존재 | `origin/main..HEAD` |
| 3 | 최근 태그 (`git describe --tags --abbrev=0`) | `<tag>..HEAD` |
| 4 | 위 셋 모두 실패 | `HEAD~10..HEAD` |

```bash
"${CLAUDE_PLUGIN_ROOT}/skills/ship/scripts/resolve_ref_range.sh" <project>
```

4순위(`HEAD~10..HEAD`)로 떨어졌으면 그 사실을 사용자에게 **명시**한다. 범위가 부정확할 수 있다.

### Step 1 — 변경 수집

```bash
git log --oneline --no-merges <range>
git diff --stat <range>
git diff <range> -- '*.py' '*.ts' '*.tsx' '*.java' '*.go' '*.sql' '*.yaml' '*.yml'
```

확장자 필터로 lock 파일·빌드 산출물·에셋을 걸러낸다.

커밋 메시지에서 **지표 코드 / 이슈 번호 / 도메인 키워드**를 추출한다. 이게 Step 2 의 검색어가 된다.
커밋 메시지가 `fix` 뿐이라 추출할 게 없으면, **diff 를 직접 읽어 무엇이 바뀌었는지 요약**한다.

### Step 2 — 영향 페이지 후보

3단계로 좁힌다.

1. **파일명 직접 언급** — 변경된 파일 경로가 본문에 등장하는 페이지
2. **키워드** — Step 1 에서 뽑은 키워드로 본문 검색
3. **저인망** — `runbook` / dictionary / design-guide 계열 페이지는 코드 변경에 자주 영향받으므로
   키워드가 안 걸려도 후보에 넣고 한 번 훑는다

```bash
"${CLAUDE_PLUGIN_ROOT}/skills/ship/scripts/list_candidate_pages.sh" <project> <kw1> <kw2> ...
```

키워드 목록은 `references/keyword-index.md` 참고.

### Step 3 — 페이지별 구체 제안 (승인 게이트)

각 후보에 대해 **바꿀 내용을 그대로** 보여준다.

```
wiki/<p>/세션 관리.md
  - 세션은 애플리케이션 로컬 메모리에 30분간 보관된다.
  + 세션은 Redis 에 30분(TTL)간 보관된다. 2026-02-14 배포(`a1b2c3d`)에서 전환.
```

"뭔가 업데이트가 필요해 보입니다" 같은 **추상적 제안은 금지**다. 구체적인 before/after 를 못 만들겠으면
그 페이지는 제안하지 말고 **"수동 검토 필요"로 분류만** 해서 보고에 넘긴다.

승인은 **페이지 단위**로 받는다. 사용자가 "전부 적용해"라고 **명시적으로 말한 경우에만** 일괄 적용한다.

### Step 4 — 적용

승인된 페이지만 수정한다. 수정한 페이지는 frontmatter `updated` 를 **오늘 날짜**로 바꾼다.
이 값이 `wiki-lint` stale 판정의 유일한 근거다.

### Step 5 — 기록

`knowledge-ingest` 의 **Query 모드**로 `wiki/<p>/log/deployments.md` 에 prepend 한다.

```markdown
## [2026-02-14] deployment | 세션 저장소 Redis 전환 외 3건

**배경**: 스케일아웃 시 세션 유실.
**결론**: `a1b2c3d..f7e8d9c` 배포. Redis 세션 + 재처리 상한 조정.
**수정된 페이지**: [[세션 관리]], [[배치 재처리]]
**수정된 파일**: `src/auth/session.py`, `src/batch/retry.py`
**요약**: 위키 2건 갱신, 1건 수동 검토 필요.
```

**커밋 SHA 는 필수다.** 없으면 다음 ship 이 1순위 근거를 잃고 범위를 추측하게 된다.

이어서 `_MOC.md` "최근 활동"에 1줄 prepend (최신 5건 유지).

### Step 6 — 보고

```
ship 완료

프로젝트   : <project>
ref 범위   : a1b2c3d..f7e8d9c (근거: deployments.md 최상단 SHA)
커밋       : 7건 (merge 제외)
갱신 페이지: [[세션 관리]] · [[배치 재처리]]
미적용     : [[결제 게이트웨이]] (승인 거절), [[운영 용어집]] (수동 검토 필요)
log        : wiki/<project>/log/deployments.md 에 1건 prepend (SHA f7e8d9c)
```

## `--queue` 모드

배포 직후에 위키 정리까지 하기 어려울 때, 배포 사실만 큐에 쌓아 두고 나중에 몰아서 처리한다.

```bash
"${CLAUDE_PLUGIN_ROOT}/skills/ship/scripts/process_queue.sh" list         # 대기 목록
"${CLAUDE_PLUGIN_ROOT}/skills/ship/scripts/process_queue.sh" peek         # 다음 1건
"${CLAUDE_PLUGIN_ROOT}/skills/ship/scripts/process_queue.sh" dequeue      # 처리 후 제거
"${CLAUDE_PLUGIN_ROOT}/skills/ship/scripts/process_queue.sh" purge-stale  # origin 에 없는 SHA 제거
```

큐 파일은 `~/.claude/pending_ships.json` 이다.

> **큐 N 건 = interactive 세션 N 회다.** 각 항목마다 Step 2~5 를 사람 승인과 함께 돌아야 한다.
> 10건이 쌓였다면 10번의 왕복이 필요하다는 뜻이므로, 밀리기 전에 그때그때 처리하는 편이 싸다.

큐에 항목을 넣는 **git hook 은 이 레포에 포함하지 않는다.** 설치를 원하면 README 부록의 안내를 따른다.
(hook 은 사용자 저장소를 건드리므로 플러그인이 임의로 설치할 성질의 것이 아니다.)

## 참고 자료

- `references/keyword-index.md` — 코드 변경 유형 → 검색 키워드 매핑. Step 2 에서만 연다.
  **첫 호출에 미리 읽지 말 것.**

## 실패 모드

1. **범위를 못 찾아 임의로 크게 잡는다** — 4단 우선순위를 순서대로 시도하고, 4순위로 떨어졌으면
   그 사실을 사용자에게 알린다. `--all` 이나 전체 히스토리 diff 는 쓰지 않는다.
2. **매핑 불가 프로젝트에 자의적으로 매핑한다** — repo 명에 대응하는 `wiki/<p>/` 가 없으면 묻는다.
   비슷한 이름의 폴더에 밀어 넣지 않는다.
3. **"뭔가 업데이트가 필요해 보임" 같은 추상 제안을 한다** — 구체적 before/after 를 못 만들면
   제안하지 말고 "수동 검토 필요"로 분류만 한다.
4. **일괄 적용한다** — 페이지별 승인이 기본이다. yes-to-all 은 사용자가 명시적으로 요청했을 때만.
5. **커밋 SHA 를 빠뜨린다** — 다음 ship 의 ref 키가 사라진다. deployments entry 에 SHA 필수.
6. **`updated` 를 갱신하지 않는다** — 고친 페이지가 stale 로 잡히거나, 반대로 안 고친 페이지가
   최신인 척하게 된다.
7. **커밋 메시지가 "fix" 뿐인데 그대로 옮긴다** — 메시지가 무의미하면 diff 를 직접 읽어 요약한다.

## 유틸 스크립트

| 스크립트 | 역할 |
| --- | --- |
| `scripts/resolve_ref_range.sh <project>` | 4단 우선순위로 ref 범위 결정. 범위와 근거를 출력 |
| `scripts/list_candidate_pages.sh <project> <kw...>` | 파일명 + 본문 grep, 중복 제거한 상대경로 목록 |
| `scripts/process_queue.sh peek\|list\|dequeue\|purge-stale` | `~/.claude/pending_ships.json` 원자적 조작 |

모두 `VAULT_ROOT` 가 없으면 즉시 실패한다.
