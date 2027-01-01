# CLAUDE.md

## SPEC 작업 규칙

**홈페이지를 바꿀 때는 항상 `SPEC.md` 를 먼저 고친다.**

- `SPEC.md` 가 원본이고 코드는 그 결과다. 요청에 SPEC 이라는 말이 없어도 이 규칙을 따른다.
- 순서: `SPEC.md` 를 읽는다 → 바뀔 내용을 `SPEC.md` 에 쓴다 → 코드를 `SPEC.md` 에 맞춘다 → `SPEC.md` 4장의 항목을 확인한다.
- 자동 갱신, 검사, 되돌리기, 알림을 바꿀 때는 `OPERATIONS-SPEC.md` 를 먼저 고친다.
- SPEC 과 코드를 같은 commit 에 넣는다.
- `index.html` 을 고치면 Version 을 1 올리고 Updated 시각을 바꾼다. 예외는 `SPEC.md` 1.1을 따른다.
- 자세한 작업 순서는 `.claude/skills/spec-driven-operation/SKILL.md` 에 있다.

## Git 작업 규칙

**항상 `main` 에 push 한다.**

- 새 브랜치와 pull request 를 만들지 않는다.
- 세션이 별도의 작업 브랜치(예: `claude/...`)를 지정하더라도 이 규칙이 우선한다. 그 브랜치에서 작업했다면 `main` 으로 병합하고 `main` 만 push 한다.
- 강제 push 는 하지 않는다.
