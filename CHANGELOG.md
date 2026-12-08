# 변경 기록

이 프로젝트의 주요 변경 사항을 버전별로 적습니다. 형식은 [Keep a Changelog](https://keepachangelog.com/ko/1.1.0/)를, 버전은 [Semantic Versioning](https://semver.org/lang/ko/)을 따릅니다.

새 버전을 낼 때는 맨 위에 `## [x.y.z] - YYYY-MM-DD` 섹션을 추가하고 `vx.y.z` 태그를 push합니다. 그 섹션 내용으로 GitHub Release가 자동으로 만들어집니다.

## [0.1.0] - 2026-12-08

첫 공개 버전입니다.

### 주제

- 매일 08:00 KST에 AI가 정답이 하나로 정해지지 않는 기술 질문을 만들어 GitHub Issue로 올리고, `topics/YYYY/MM/`에 Markdown으로 커밋합니다.
- `config.json` 분야를 순환하고, 최근 주제와 겹치지 않게 합니다. 분야는 영어 라벨로 Issue에 붙습니다 (AI가 목록에서 1~3개 선택).
- 난이도(초급·중급·고급) 기준과 예시를 프롬프트와 README에 정의했습니다. 수동 실행에서 난이도를 고를 수 있습니다.
- 주제를 받을 요일(`topic_days`)과 열린 주제 수 제한(`max_open_topics`)을 설정할 수 있습니다.
- "주제 요청" Issue 양식으로 모바일에서도 주제를 요청할 수 있습니다. 요청 Issue가 그대로 주제 Issue로 바뀝니다.

### 토론

- 저장소 소유자가 댓글을 달면 AI가 결론 없이 반론과 후속 질문만 답합니다. 모든 AI 출력은 한국어입니다.
- 댓글 명령어 `/hint`, `/deeper`, `/example`, `/interview`로 답글 방식을 바꿀 수 있습니다. `prompts/commands/`에 파일을 추가하면 명령어가 늘어납니다.
- AI가 답글마다 논증 진행도(주장·근거, 반례 대응, 조건·한계, 대안 비교, 입장 정리)를 판단합니다. 답글에는 보이지 않고, 내 댓글 수와 진행도가 기준(`wrap_up`)을 채우면 마무리를 제안합니다.
- `/end`로 토론을 마무리하면 내 논증을 정리한 결론과 AI 보충 의견이 댓글로 달리고, Issue가 닫히며 주제 파일의 `## 결론`과 주제 색인에 남습니다. `/end 내 결론`처럼 쓰면 그 문장이 결론이 됩니다.
- Issue를 Close하면 토론 전체와 완료일이 주제 파일의 `## 토론 기록`에 정리됩니다.
- 주제와 답글에 어떤 AI가 작성했는지 서명이 붙습니다.

### AI provider

- GitHub Copilot CLI, Gemini, Groq, Cloudflare Workers AI를 지원합니다. OpenAI 호환 API는 설정만으로 추가할 수 있습니다.
- `provider_order`로 우선순위를, `provider_mode`로 실패 시 동작(`fallback`: 다음 provider로 / `single`: 그대로 실패)을 정합니다. 기본은 Copilot 우선입니다.

### 프로필과 기록

- 프로필 README용 SVG 카드 3종(전체·컴팩트·최근 고민) × 테마 5종과 shields.io 배지를 만들고, `BADGES.md` 갤러리에서 고를 수 있습니다.
- 고민 완료, 주 연속(주 단위), 내 댓글, 평균 토론 턴, 분야별 개수를 보여줍니다.
- 분야별 주제 색인(`topics/README.md`)과 GitHub Pages 홈(`docs/`)을 자동으로 만듭니다.

### 공유

- 템플릿 저장소로 쓸 수 있습니다. 복사한 저장소에서 `Setup` Workflow를 한 번 실행하면 원래 주인의 기록이 지워지고 새 저장소에 맞게 정리됩니다.
- `v*` 태그를 push하면 이 파일의 해당 섹션으로 GitHub Release가 만들어집니다.
