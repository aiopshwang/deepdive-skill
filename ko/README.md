# deepdive 한국어판

Claude Code 와 Codex 의 겉핥기를 막는 스킬 deepdive 의 한국어판입니다. 에이전트가 일하기 전에 무엇을 열어 볼지 말하고, 요약 대신 실물을 열고, 결론마다 읽은 곳을 달고, 끝에 본 것 · 못 본 것 · 내가 지은 것을 적게 합니다. 가장 큰 일에는 장부를 남기고, 도구가 옮겨 적은 문장을 받아 둔 원문과 맞대 센 수로 보고하게 합니다.

영어판과 절차가 같고 장부 도구(`scripts/ledger.py`)도 같습니다. 스킬 본문과 설명 글, 그리고 글마다 도는 훅의 안내가 한국어입니다. 장부는 `ledger.py init <이름> --lang ko` 로 한국어로 만듭니다.

- 까는 법과 쓰는 법: [../README.ko.md](../README.ko.md)
- 스킬 본문: [skills/deepdive/SKILL.md](skills/deepdive/SKILL.md)
- 장부의 꼴: [skills/deepdive/references/ledger.md](skills/deepdive/references/ledger.md)

Claude Code 에 플러그인으로 깔 때는 아래 한 줄을 씁니다.

```
/plugin install deepdive-ko --marketplace aiopshwang/deepdive-skill
```

까는 스크립트로 깔 때는 `python3 install.py --lang ko --hook` 을 씁니다. 영어판과 한국어판은 한 번에 하나만 깝니다.
