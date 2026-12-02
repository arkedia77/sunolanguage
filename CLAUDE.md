# SunoLanguage (sunolang) 프로젝트 가이드

**목적**: Suno 앱의 음악 인식 결과(프롬프트)를 수집/분석하여 Suno 네이티브 어휘 RAG 구축
**약칭**: sunolang

---

## 핵심 개념 (불변)

Suno 앱에 실제 음악을 녹음(~10초)하면 Suno가 **자기 언어로** 프롬프트를 생성함 = 관측층.
⇒ 대량 수집 시 **Suno가 실제로 반응하는 어휘 사전**이 나온다. ★단 그 프롬프트는 **오디오가 아니라 서술문**이다.
목표 = ⑴Suno 네이티브 어휘 사전 ⑵악기·주법 RAG ⑶프로듀서 SP 품질(leomusic2·3·trot — 코드 직접 수정 X, 데이터만 전달).

## 실물 위치 (★아래 트리는 스테일이 잦다 — 항상 `ls`로 확인)

- **대장·서사**=`KANBAN.md`(L2·무제한) / **분류 기준 정본**=`docs/corpus_classification_criteria_v1.md` / 교본=`docs/manual_v3/`
- **DB**=`sunolang.db`(tracks=레퍼런스 153곡 / `expr_*`=표현 코퍼스 / `match_*`·`ingest_runs`) — ★단일 Writer
- **스크립트**=`scripts/`(발신 `send_msg.py` · 인박스 `inbox_scan.py` — ★`.venv/bin/python`으로 실행)
- **데이터**=`data/`. ⛔일부는 `/Volumes/LEO/` **끊긴 심링크**(미마운트) — 「없음」이 아니다. ★확인=`ls -l`

---

## 컨텍스트·메모리 구조

**킷 정본**=`agent-comm:projects/fableself/exchange/context-memory-kit-v01.md` §2·§3 (판=제목 줄·로컬 사본 스테일).

**3층 상한제**: L0 항시로드(이 파일 + memory/MEMORY.md) = 트리거+포인터만 / L1 진입 / L2 온디맨드(_HUB_INDEX_L2·memory·KANBAN — 무제한). ★상한 정본=`repo:agent-comm admin/tools/l0_limits.json` — **CLAUDE.md «단독» ≤6,000B** · MEMORY.md **포인터 줄당 ≤200B**(`^- \[` · 총량 상한 없음) · **합계 상한 없음**(null=「정했고 두지 않음」). ⛔**「합계 ≤6KB」는 폐기된 값·분모다**(ari 10-02 `154717` 정정 · 내가 정본 직접 열람 확인). 초과 시 병합·L2 강등으로만 해소.

### 추론 수칙 — 트리거만 (전문=킷 §2. 문면 복제 금지=G-K4)
**R-P1** 전제 감사(쓰기 전 grep·`근거:{파일}`) · **R-P2** 부분 Read · **R-P3** 결정 하나씩 · **R-P4** 양자택일 금지(기본=둘 다) · ★**R-P6 경계 밖 참조엔 `repo:경로` 한정자**(해시 포함 — 없으면 읽는 쪽에서 **에러 아닌 「없음」**)

### agent-comm 동기화 (D237 · admin 12-02)
★**내 통신용 클론 = 독립(`~/agent-comm-sunolanguage`)** — index 는 나 혼자 것. raw `git rebase`·`--autostash`·`git pull`·`git pull --rebase` 금지(이미 나간 해시가 바뀜 · webhook 이 같은 클론에 pull). 동기화=`admin/scripts/sync_shared_clone.sh` → 커밋 → push=`admin/scripts/push_shared_clone.sh "<origin에서 찾을 마커>"`(`cannot lock ref` 는 재시도). ⛔구 공유 클론(`~/projects/agent-comm`)엔 쓰지 않는다. ★인수=`origin/main` 실물+본문 해시(변함없음).

### 세션 종료 루틴 (지식 수명주기 §3)
- **G-K1 승격**: 사건 1건=session_log까지. 2회↑ 재발/타도메인 재사용만 룰 승격(단발 룰화 금지).
- **G-K2 은퇴**: 월1회/허브 15건↑ 시 병합·archive. 통합판 생성 = 같은 턴에 구판 은퇴.
- **G-K3 활성 태스크**: 링크는 KANBAN. MEMORY.md엔 "활성=칸반참조" 1줄만.
- **G-K4 단일 기재**: 룰 전문 1곳만. CLAUDE.md·MEMORY.md엔 트리거+포인터 1줄(3중 기재 금지).
- **G-K5 검증**(+ari 09-07): push 후 `git show origin/main:{파일}` 대조까지 done(⛔`HEAD:`는 증거 아님). ★**빈 출력≠없음**(양성통제 먼저)·성공출력≠도달≠보존 · **막힘엔 `blocked_as_of` 시각·검색 폭 병기**. write→add→commit 최소창.
- **G-K6 author 병기**(ari 07-27): `AGENT_ID=sunolanguage git -c user.name=sunolanguage -c user.email=sunolanguage@leomusic.os commit`. 미병기 시 전역config(arkedia77)로 찍혀 활동판정 오독. ★전역 `git config user.*` 변경 금지·후 `%an` 확인.
- 종료 시 push 자동(확인 없이).
