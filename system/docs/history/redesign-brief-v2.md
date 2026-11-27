# dealgate 재설계 지시서 v2 — 메모 파이프라인 → 발굴·평가 두 모드의 스크리닝 앱

> 이 파일을 Claude Code / Codex 세션에 넘기세요. 예: "redesign-prompt.md를 읽고 Phase 1부터 진행해줘."
> "기본값" 표시 항목은 확정 전 결정입니다. 바꾸려면 실행 전에 이 파일을 고치세요.
> v1(단일 스크리닝 파이프라인) 대비 바뀐 점: 두 모드 분리, 데스크톱 앱을 최종 형태로 전제, Phase 0 조사 결과 반영.

---

## 0. 최종 형태와 이번 범위

**최종 형태:** Mac·Windows에서 돌아가는 데스크톱 앱 하나. 그 안에 두 기능이 있다.
- **발굴(Discover):** 범위를 주면 어떤 회사들이 무엇을 하고 있는지 찾는다.
- **평가(Evaluate):** 회사(들)를 주면 사용자의 thesis 기준별로 증거를 정렬한다.

둘은 **독립된 입구**다. 발굴 → 평가로 이어질 수도 있고, 이미 아는 회사라면 평가만 바로 할 수도 있다. 발굴만 하고 끝낼 수도 있다.

**이번 재설계의 범위 (기본값):** 데스크톱 셸(Tauri/Electron 등)은 만들지 않는다. 이번에는 **앱의 엔진과 화면(HTML)**을 이 저장소 안에서 완성한다. 단, 나중에 데스크톱 셸이 그대로 감쌀 수 있게 설계한다(§6).

Word, PDF, PPT, 완성형 투자 메모는 만들지 않는다.

## 1. 유지하는 원칙

- **AI는 사실을 모으고 정리한다. 판단은 사람(DECIDER)이 한다.** advocacy 구간이 사라지므로 시스템 전체가 처음부터 끝까지 중립이다.
- **꿰매지 않는다.** 서로 다른 숫자는 둘 다, 각각 무엇을 측정했는지와 함께.
- **지어내지 않는다.** 공개 소스 기본. 핵심 주장마다 `company self-reported / independent source / unverified`. MOU·LOI·파일럿·반복 유료 고객을 섞지 않는다. 얇으면 얇다고 쓴다.
- **개수를 채우지 않는다.** 0개도 정상.
- **닿지 못한 소스는 human-only 체크리스트로.**
- **원문 언어 그대로 읽는다.** 지역 플레이북(L1–L4, `sourcing/sources.json`) 유지.
- **사후 추적은 성적표가 아니다** (기존 RULES §10 유지).

## 2. 공통 코어 (두 모드가 함께 쓰는 것)

### 2-1. Thesis — 사용자 단위 고정 입력
- 위치: `theses/<name>.json`. 여러 개 가능. 두 모드 모두 같은 파일을 읽는다.
- 구조:
```json
{
  "name": "default",
  "hard_filters": [
    {"id": "stage", "rule": "most recent completed round in Seed–Series A; Series B exception"},
    {"id": "cn-offshore", "region": "China", "rule": "offshore USD structure"}
  ],
  "hunt": ["B1", "C5"],
  "criteria": [
    {"id": "B1", "coordinate": "B1", "label": "Technical superiority",
     "evidence_for": "(사용자 작성)", "evidence_against": "(사용자 작성 / killer)"}
  ]
}
```
  - `hard_filters`: 발굴에서 목록 제외에 쓰이고, 평가에서는 제외하지 않고 **충족/미충족/확인불가를 표시만** 한다(이미 아는 회사를 평가 앱이 숨기면 안 된다).
  - `hunt`: 발굴이 어떤 채널을 먼저 팔지 정하는 좌표(기존 `/source` 2단계).
  - `criteria`: 평가 매트릭스의 열. A/B/C/D 좌표(`system/hypothesis-themes.json`)가 기준을 정의하는 틀이다. 좌표 체크(B without C 등)는 thesis 단위로 출력.
- **에이전트는 thesis를 대신 쓰지 않는다.** 좌표 메뉴와 후보만 제시하고, 사용자가 지우고 고치고 추가해야 확정.
- 기존 `sourcing/investor-profile.json` 이전: `target_stage` → stage hard_filter / Series B "왜 아직 늦지 않았나" → criterion / `region_preconditions`(중국 ON) → 지역 한정 hard_filter / `regions` 목록 → 발굴 범위 메뉴(필터 아님) / `filter_priority` → 삭제(순위 없음). 백로그의 "pre-seed는 라운드명이 아니라 실체로" 항목은 thesis 최초 작성 시 사용자에게 묻는다.

### 2-2. 증거 규칙과 verifier
- 증거 항목 공통 형식: `{claim, source, grade, date, ref}`. ref는 기준별(`B1-1`)이며 **재번호 금지**.
- `research-verifier`는 두 모드 공통. 출처·등급·숫자를 독립 재확인하고 BLOCKER를 표시. 판정하지 않는다. BLOCKER 항목은 화면에서 확립된 사실로 보이지 않게 표시.

### 2-3. 회사 레코드 — 두 모드를 잇는 형식
`companies.json` 항목: `{slug, name, one_line, what_they_do, why_now, team, stage, region, traction:[{claim, grade, source}], found_via: "L1|L2|L3|L4 + source", links}`.
발굴의 출력이자 평가의 입력. 평가에서 사용자가 회사 이름만 입력하면 평가 모드가 이 레코드를 먼저 채운다.

## 3. 발굴 모드 (Discover)

| 단계 | 내용 |
|---|---|
| 범위 | 산업·지역·스테이지를 매번 새로 고른다(`sourcing.py menu`). thesis 선택 |
| 스윕 | `deal-sourcer`가 지역 플레이북 순서대로 L4→L2→L3, L1은 지도로만. always-on 레이어 병행 |
| 컷 | **hard_filter와 범위 밖만 자른다(기본값).** 기술 우위 등 질적 판단으로는 자르지 않는다 — 그건 평가의 일. 잘린 회사는 이유와 함께 `cuts`에 구조화해서 기록 |
| 출력 | `runs/discover/<date>-rN/companies.json`, `coverage.json`, `landscape.html` |
| 사람 | 화면에서 회사를 골라 **"평가로 보내기"** → 평가 모드 입력이 된다 |

- 발굴은 기준별 증거를 만들지 않는다. 회사 프로필(§2-3)까지만.
- `landscape.html`: 맨 위에 커버리지(무엇을 스윕했고 못 했는지, human-only 체크리스트, 컷 개수와 이유) → 회사 카드 목록. 기본 정렬은 발견 순서 또는 이름순.

## 4. 평가 모드 (Evaluate)

| 단계 | 내용 |
|---|---|
| 입력 | 회사 1개 이상(발굴에서 넘어오거나 이름 직접 입력) + thesis. 선택적으로 비공개 자료(덱 등) |
| 프로필 | 이름만 들어온 회사는 §2-3 레코드부터 채운다 |
| 자료 정리 | `/ingest` 유지(기본값): 넣은 자료를 목록화하고 읽지 못한 파일 표시. 비어 있는 게 정상, 절대 요청하지 않는다 |
| 증거 수집 | `screener`가 회사 하나씩 맡아 기준별 for/against/gaps 수집. 좌표의 `probe` 필드(market/product/team/deal)로 어떤 소스를 먼저 볼지 분기. 회사 간 병렬 |
| 검증·병합 | verifier → `integrator`가 `evidence.json`으로 병합, conflicts 기록. 요약·판정 금지 |
| 출력 | `runs/evaluate/<date>-rN/evidence.json`, `matrix.html` |
| 사람 | 셀마다 fit / no-fit / unsure + 메모 → `decider.json` |

**셀 형식:**
```json
{"company": "slug", "criterion": "B1",
 "for": [...], "against": [...],
 "gaps": [{"what": "...", "why": "human-only: login", "source_hint": "InnoForest"}],
 "conflicts": [{"a": "B1-1", "b": "B1-3", "what_each_measures": "..."}],
 "decider": null}
```

**에이전트가 절대 채우지 않는 것:** `decider`, 점수·등급·순위, 종합 의견, 회사 간 비교 결론.

**앵커링 방지 규칙:**
- for와 against는 같은 시각적 무게로 나란히.
- 셀 색은 증거의 양과 출처 등급(coverage)만. 방향을 색으로 암시하지 않는다.
- "적합도순" 정렬 없음. decider 판정 입력 후에는 그 판정으로 정렬 허용.
- 빈칸은 정상 상태로 보여준다.
- 화면 구성: 상단 커버리지·conflicts·BLOCKER 모음 → 매트릭스(행=회사, 열=기준) → 셀 상세(for/against/gaps/conflicts 나란히, 출처 링크·등급 태그) → decider 입력. hard_filter는 열이 아니라 회사 행의 배지로 표시.
- 회사 1개만 평가해도 같은 화면(행이 하나인 매트릭스).

## 5. 사후 추적 (`/followup`) — 기존 기능 이전 (기본값)
- 대상: 딜 대신 **평가된 회사와 decider 판정**, 그리고 **발굴에서 잘린 회사**(`cuts`가 구조화되므로 이제 가능 — 백로그의 미해결 항목 해소).
- 원칙은 RULES §10 그대로: 교훈을 대신 쓰지 않고, 적중률을 계산하지 않는다.

## 6. 데스크톱 앱을 위한 설계 제약

나중에 셸이 이 저장소를 그대로 감쌀 수 있도록:
- **엔진과 화면을 분리한다.** 모든 단계는 `system/scripts/`의 CLI로, **JSON 입력 → JSON 출력**. 화면은 JSON에서 스크립트가 생성(`render_landscape.py`, `render_matrix.py`). 에이전트가 HTML을 손으로 쓰지 않는다.
- HTML은 외부 의존 없는 self-contained 파일. 데스크톱 셸이 같은 파일을 웹뷰로 띄울 수 있게, **데이터는 `<script type="application/json">`으로 주입**하고 렌더 로직은 데이터와 분리.
- decider 입력은 지금은 localStorage + "JSON 내보내기", 나중에 셸에서는 파일 쓰기로 교체될 수 있게 저장 함수를 한 곳에 모은다.
- **판정 보호는 엔진 코드에서 강제한다.** `render_*`와 `integrator` 출력 검증기가 `decider` 값이 `decider.json` 외의 출처에서 들어오면 실패. Claude Code 훅(`gate_hook.py`)은 보조 장치로 유지하되, 훅이 없는 환경(데스크톱 앱)에서도 규칙이 지켜져야 한다.
- 에이전트 프롬프트는 `prompts/`에만. Claude Code·Codex 명령은 얇은 래퍼. 나중에 셸이 Claude Agent SDK로 같은 프롬프트를 호출한다.
- 실행 상태는 run 폴더 단위의 작은 `run.json`(단계, 시각, thesis 버전). 7단계 딜 상태 머신은 없앤다.
- Python 표준 라이브러리만. `python-docx`, `python-pptx` 제거.

## 7. 저장소 구조 (목표)

```
theses/                 사용자 thesis (여러 개)
sourcing/               sources.json, menu.json (유지)
runs/discover/<id>/     companies.json, coverage.json, landscape.html
runs/evaluate/<id>/     input/, evidence.json, decider.json, matrix.html
prompts/                RULES.md, agents/, commands/   ← 단일 원본
system/scripts/         엔진 CLI + render + sync_runtimes + 검증기
system/tests/           unittest
system/examples/        sample-discover/, sample-evaluate/ (합성 데이터, 가짜임을 명시)
```

**명령 (기본값):** `/init`, `/thesis`, `/discover`, `/evaluate <회사…|run-id>`, `/ingest`, `/followup`, `/status`, `/backlog`. `/start`는 "발굴 / 평가 / 이어하기"를 묻는 입구로 다시 쓴다.

**에이전트:** `deal-sourcer`(유지), `screener`(리서치 4종 통합), `research-verifier`(유지), `integrator`(pm-lead 축소).

**삭제:** `build_docx.py`, `build_onepager.py`, `conclusions.py`, `new_deal.py`, `gate.py`의 7단계 상태 머신(공용 유틸은 `lib_state.py`로), `system/templates/*`, `onepager-spec.md`, persona 3종, 명령 `/select /hypothesis /research /conclude /draft /roundtable /route /build /approve /close /source`(→ `/discover`), `system/examples/sample-deal/`, `deals/`(`_probe2`, `_probe3` 포함).

## 8. 작업 방식

Phase 0(조사)은 끝났다. 위 목록이 그 결과다. 이 저장소는 iCloud 동기화 폴더 안에 있어 일부 파일이 일시적으로 읽히지 않을 수 있다(`Resource deadlock avoided`). 그런 파일은 건너뛰지 말고 재시도하거나 사용자에게 알린다.

**Phase 1 — 안전장치**
- 현재 상태 커밋 + `v1-memo-pipeline` 태그. 삭제는 태그로 복구 가능하게.

**Phase 2 — 구현** (단계마다 커밋, 테스트 통과 후 다음으로)
1. 공통 코어: thesis 스키마 + 검증 + `/thesis` + `themes.py` 연결 + investor-profile 이전
2. 회사 레코드·증거 항목 스키마와 검증기(판정 보호 포함)
3. 발굴: `sourcing.py` 재사용 → `/discover` → `companies.json`·`coverage.json`(cuts 구조화) → `render_landscape.py`
4. 평가: `screener`·`integrator` 프롬프트, `/evaluate`, `/ingest` 이전 → `evidence.json` → `render_matrix.py`
5. `/followup` 이전
6. 훅·허용 목록 갱신, 테스트(판정 보호, render 1:1, hard_filter 동작 차이(발굴=제외/평가=표시), 좌표 체크, followup)
7. 메모 파이프라인 파일 삭제, `requirements.txt` 정리
8. 합성 샘플 두 개 생성

**Phase 3 — 문서**
- `prompts/` 수정 후 `sync_runtimes.py`로 `CLAUDE.md`, `AGENTS.md`, `.claude/`, `.codex/`, `.agents/` 재생성. 손으로 고치지 않는다.
- `README.md` 재작성. `deal-memo-system.md`는 설계 근거 문서로 개정하고 이름도 바꾼다(기본값: `system/docs/design.md`). 왜 메모 파이프라인에서 바꿨는지 개정 기록을 남긴다.
- 저장소 안 프롬프트·문서는 영어. 사용자와의 대화는 `config.json`의 `language.conversation`.

## 9. 이번 범위 밖 (backlog.md로)
- 데스크톱 셸 자체(Tauri/Electron 선택, 설치 패키징, API 키 관리)
- 여러 thesis로 같은 증거를 재정렬
- 여러 사용자가 판정을 합치는 기능
- 라오스·캄보디아·미얀마 플레이북
