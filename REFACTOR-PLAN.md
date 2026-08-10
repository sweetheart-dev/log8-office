# Flask Blueprint 리팩터 계획

## 원칙

- 외부 HTTP 계약(URL, 메서드, 상태 코드, JSON/파일 응답)과 기존 Flask endpoint 이름을 유지한다.
- 1단계에서는 요청 문맥의 `request.blueprint is None`도 유지한다. 따라서 이 호환성 제약을 명시적으로 해제하기 전에는 에셋 Blueprint 전용 훅/오류 처리기를 추가하지 않는다.
- 한 단계에는 응집된 도메인 경계 하나만 옮기고, 도메인 간 공유 코드는 다음 단계 전까지 성급히 추상화하지 않는다.
- 각 단계는 라우트 등록 계약, 대표 응답 회귀 테스트, 실제 애플리케이션 import 및 스모크 테스트로 검증한다.

## 1단계 — 이번 변경

`/assets/*` 라우트와 에셋 생성에 전용되는 `/config/gemini` 라우트를 `backend/routes/assets.py`의 Blueprint로 옮긴다.

이 묶음은 에셋 편집 세션 인증, 이미지/파일 처리, 에셋 위치·기본값 저장, 배경 생성·즐겨찾기라는 하나의 운영 경계를 공유한다. 반면 사무실 상태와 에이전트 참여 수명주기에는 관여하지 않으므로 첫 분리에서 핵심 API의 위험을 제한할 수 있다. 메인 화면이 사용하는 무작위 즐겨찾기 적용 헬퍼도 같은 에셋 상태를 소유하므로 함께 이동하되, `app.py`가 이를 명시적으로 import해 기존 호출 흐름을 유지한다.

## 후속 단계 — 계획만

1. 에이전트 수명주기 Blueprint: `/agents`, `/agent-approve`, `/agent-reject`, `/join-agent`, `/leave-agent`, `/agent-push`와 join-key/agent-state 전용 헬퍼를 묶는다. 동시성 잠금과 파일 초기화 시점을 먼저 회귀 테스트로 고정한다.
2. 사무실 상태·메모 Blueprint: `/status`, `/set_state`, `/health`, `/yesterday-memo`를 상태 읽기/쓰기와 메모 조회 경계로 분리한다. 자동 idle 저장 부작용과 날짜/인코딩 사례를 테스트한다.
3. 페이지 Blueprint: `/`, `/join`, `/invite`를 정적 페이지 제공 경계로 분리한다. 캐시 버스팅 HTML과 응답 헤더 계약을 고정한 뒤 옮긴다.
4. 애플리케이션 조립 정리: Blueprint 분리가 끝난 뒤에만 앱 팩토리 도입과 import 경로 패키지화를 검토한다. 이 단계 전에는 실행 방식(`python backend/app.py`)을 바꾸지 않는다.

## 작업공간 기록

- worktree: `/Users/pppp/orca/workspaces/log8-office/split-app-codex`
- branch: `IISweetHeartII/split-app-codex`
- finish policy: 명시 없음(PRESERVE — merge/push/삭제하지 않음)
- 변경 전 기준선: `python3 -m pytest -q`는 `No module named pytest`로 실행 불가. 저장소에는 기존 단위 테스트가 없으며 `scripts/smoke_test.py`만 존재한다.

## 1단계 검증 기록

- 시각/기준 SHA: `2026-08-10 12:37:19 KST` / `3ce11b2b20bc58d6678afe38e4c944214821daf6` (작업 커밋 없음)
- `PYTHONPATH=backend python3 -m unittest discover -s tests -v` → exit 0, 4 tests OK
- `python3 -m compileall -q backend tests` → exit 0
- `ruff check backend/routes/assets.py tests/test_assets_blueprint.py` → exit 0, All checks passed
- 원본/이동 함수 AST 비교 → 41개 함수, 본문 차이 0개
- 실제 import 검사 → `blueprints=['assets']`, `asset_rules=22`, 기존 endpoint 이름 및 프로젝트 루트 동일
- 새 서버 프로세스 + `python3 scripts/smoke_test.py --base-url http://127.0.0.1:19137` → exit 0, `[smoke] PASS` (테스트가 바꾸는 `state.json`은 원본으로 복구)
- handoff: 현재 worktree와 브랜치를 보존한다. 후속 검토자는 merge/PR/discard 중 승인된 정책을 별도로 선택한다.
