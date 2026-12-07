# 창고지기

원장 시스템의 재고 기록을 보고용 사본으로 옮기는 작은 서비스다.

- `src/sync/` — 밤마다 도는 옮기기 작업
- `docs/stores.md` — 두 저장소가 어떻게 생겼는지
- `docs/decisions/` — 정한 것과 그 까닭
- `docs/runbook.md` — 작업이 멈췄을 때 하는 일
- `vendor/anchorline/` — 정산팀이 쓰는 동기화 도구. 2026-10 에 살펴보려고 넣어 두었고, 아직 쓰지 않는다.

돌리기: `python3 -m src.sync.nightly --dump <덤프 폴더>`
