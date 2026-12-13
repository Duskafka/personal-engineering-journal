# Personal Engineering Journal

개발자로서 마주하는 기술적 질문을 매일 하나씩 받아 고민하고 기록하는 저장소입니다.

매일 아침 AI가 정답이 하나로 정해지지 않는 백엔드 기술 질문(Spring, JPA, DB, Redis, Kafka 등)을 하나 만들어 `topics/` 아래 Markdown 파일로 커밋하고, [`CHECKLIST.md`](CHECKLIST.md)에 체크박스 한 줄을 더합니다. 며칠 보지 못해도 주제는 계속 쌓이고, 나중에 하나씩 고민한 뒤 체크합니다. 받은 주제와 고민한 주제가 Markdown 파일 하나에 모여 있어서 사람도 AI도 지금까지 무엇을 했는지 바로 읽을 수 있습니다.

- 체크리스트: [CHECKLIST.md](CHECKLIST.md) (받은 날짜 순, 새 주제는 맨 아래)
- 분야별 보기: [주제 색인](topics/README.md)
- 웹 페이지: https://duskafka.github.io/personal-engineering-journal/

## 동작 방식

```text
매일 07:17 KST (또는 수동 실행)
  └─ daily-topic.yml
       ├─ 예약 실행만: 요일(topic_days) 확인, 오늘 주제가 이미 있으면 건너뜀
       ├─ AI로 주제 생성 (config.json 분야 순환, 최근 주제와 중복 회피)
       ├─ topics/YYYY/MM/YYYY-MM-DD-slug.md 작성
       └─ CHECKLIST.md 맨 아래에 "- [ ] 날짜 · [제목](파일)" 한 줄 추가 → 카드·색인 갱신 → 커밋

내가 CHECKLIST.md에서 [ ]를 [x]로 바꿔 push
  └─ checklist.yml
       └─ 새로 체크한 줄 끝에 "· 완료 YYYY-MM-DD"(KST 오늘) 추가, 체크를 푼 줄은 날짜 삭제 → 카드·색인 갱신 → 커밋

AI 호출은 config.json의 provider_order 순서대로 시도 (기본값)
  Copilot CLI → Gemini → Groq → Cloudflare Workers AI
  fallback 모드: 키가 없으면 건너뛰고, 실패(한도 초과·오류)하면 다음 provider로 넘어감
  single 모드: 첫 번째 provider만 쓰고, 실패하면 그대로 실패
```

## 사용법

### 1. 처음 설정 (한 번만)

**① GitHub 저장소 만들기**

GitHub에서 **Public** 저장소를 만듭니다. README, .gitignore, License는 추가하지 않고 빈 저장소로 만듭니다.

**② 코드 올리기**

```bash
git add .
git commit -m "Initial commit"
git remote add origin https://github.com/<사용자명>/<저장소명>.git
git push -u origin main
```

**③ AI provider 키 준비**

아래 중 **최소 하나**만 있으면 동작합니다. 여러 개를 등록할수록 한 곳이 실패해도 다음 곳으로 넘어가 안정적입니다.

| provider | 준비 | 등록할 Secret |
|---|---|---|
| Gemini | [Google AI Studio](https://aistudio.google.com/) → `Get API key` | `GEMINI_API_KEY` |
| GitHub Copilot | GitHub 계정에 Copilot이 활성화되어 있으면 끝 (Free 플랜 가능). 키 불필요 | 없음 |
| Groq | [Groq Console](https://console.groq.com/) → `API Keys` → `Create API Key` | `GROQ_API_KEY` |
| Cloudflare Workers AI | Cloudflare 대시보드 → `Workers AI` → `Use REST API` → `Create a Workers AI API Token`. 같은 화면의 `Account ID`도 복사 | `CLOUDFLARE_API_TOKEN`, `CLOUDFLARE_ACCOUNT_ID` |

**④ 키를 GitHub Secret에 등록**

저장소의 `Settings → Secrets and variables → Actions → Secrets 탭 → New repository secret`에서 준비한 키를 위 표의 이름 그대로 등록합니다. 등록하지 않은 provider는 자동으로 건너뜁니다.

키는 이곳 외에 코드, 커밋, Issue, 채팅 어디에도 붙여넣지 않습니다.

**⑤ 첫 실행으로 확인**

1. 저장소의 `Actions` 탭 → 왼쪽 `Daily Topic` → `Run workflow` → `Run workflow`.
2. 1분 정도 기다린 뒤 확인합니다.
   - `topics/YYYY/MM/` 아래에 새 파일이 커밋되었는가? 파일 앞부분의 `model:`에 어떤 AI가 썼는지 기록됩니다.
   - `CHECKLIST.md` 맨 아래에 그 주제의 `- [ ]` 줄이 생겼는가?

이후에는 매일 07:17 KST 이후 자동 실행됩니다. GitHub 예약 실행은 몇 시간까지 늦게 도착할 수 있습니다.

> 새 주제가 와도 알림은 오지 않습니다(Issue를 만들지 않음). 생각날 때 `CHECKLIST.md`를 열어 봅니다. 주제 생성이 실패하면 GitHub가 Workflow 실패 메일을 보냅니다.
>
> 기본 브랜치에 "Pull Request 필수" 같은 보호 규칙을 걸면 봇의 커밋이 막힙니다. 보호 규칙을 쓴다면 `github-actions`를 예외로 허용합니다.

### 2. 매일 사용하기

1. **주제 고르기.** [`CHECKLIST.md`](CHECKLIST.md)를 열고 `[ ]`인 주제 중 하나의 제목을 눌러 주제 파일을 엽니다. 하루에 하나씩이 아니어도 됩니다. 밀린 주제는 그대로 쌓여 있습니다.
2. **고민하기.** 주제 파일에는 고민 배경, 실무 맥락(제약 수치), 비교할 선택지, 핵심 용어, 생각해 볼 관점이 있습니다. 선택지 하나를 고르고 이유와 조건을 스스로 정리합니다. 다른 AI와 이야기해도 되고, 공책에 써도 됩니다.
3. **체크하기.** `CHECKLIST.md`에서 그 줄의 `[ ]`를 `[x]`로 바꿔 커밋합니다. GitHub 웹에서는 파일을 열고 연필(Edit) 버튼 → 수정 → `Commit changes`입니다(파일 화면의 체크박스는 눌리지 않습니다).
4. **확인.** 1분쯤 뒤 그 줄 끝에 `· 완료 YYYY-MM-DD`가 붙고, 카드·배지·[주제 색인](topics/README.md)의 고민 완료가 늘어납니다.

**체크리스트 규칙**

```md
- [x] 2026-12-11 · [블로킹 스레드와 논블로킹 이벤트 루프 중 무엇을 선택할까?](topics/2026/12/2026-12-11-blocking-vs-nonblocking-io.md) · 완료 2026-12-12
- [ ] 2026-12-13 · [다음 주제](topics/2026/12/2026-12-13-....md)
```

- 줄은 `topics/...md` 링크로 주제 파일과 짝지어집니다. 링크는 고치지 않습니다.
- 완료일은 push된 날(KST)입니다. 로컬에서 체크하고 며칠 뒤 push하면 push한 날이 됩니다. 날짜를 직접 써 두면(`· 완료 2026-12-10`) 그 날짜를 그대로 둡니다.
- 체크를 다시 `[ ]`로 바꾸면 완료일이 지워지고 완료에서 빠집니다.
- 줄 아래에 들여쓴 메모(`  - 다음에 볼 것`)나 맨 위 설명은 자유롭게 고쳐도 됩니다. 봇은 줄을 지우거나 순서를 바꾸지 않고, 새 주제를 맨 아래에 더하고 완료일만 붙이거나 뗍니다.
- 주제를 아예 빼려면 주제 파일을 지웁니다. 파일이 남아 있는데 줄만 지우면 다음 실행 때 맨 아래에 다시 생깁니다.

> 2026-12-13 이전의 주제 7개는 Issue 토론으로 받았습니다. 토론한 파일에는 `## 첫 댓글`, `## 결론`, `## 토론 기록` 섹션이 그대로 남아 있습니다.

### 3. 원하는 주제 바로 받기

`Actions → Daily Topic → Run workflow`에서 입력값을 채워 실행합니다. 모두 비워 두거나 기본값으로 둬도 됩니다. GitHub 모바일 앱의 Actions 화면에서도 실행할 수 있습니다.

| 입력 | 설명 | 예시 |
|---|---|---|
| `category` | `config.json`의 분야 이름 중 하나. 목록에 없으면 실패합니다 | `database` |
| `keyword` | 함께 고려할 자유 키워드. 목록에 없는 주제는 여기에 씁니다 | `낙관적 락` |
| `difficulty` | 이번 주제의 난이도. `config`는 `config.json`의 `difficulty`를 씁니다. [난이도 기준](#난이도-기준) 참고 | `고급` |

수동 실행은 같은 날 이미 주제가 있어도 새 주제를 만듭니다. 예약 실행은 다음 중 하나라도 해당하면 주제를 만들지 않고 카드만 갱신합니다. 이유는 Actions 실행 로그의 `Skipping scheduled topic:` 줄에 나옵니다.

- 그날 주제가 이미 있음
- 오늘이 `topic_days`에 없음

체크하지 않은 주제가 많이 쌓여도 예약 실행은 멈추지 않습니다.

### 4. 설정 바꾸기

| 바꿀 것 | 위치 | 방법 |
|---|---|---|
| 관심 분야 | `config.json` → `categories` | 영어 소문자 kebab-case로 추가·삭제. 예: `message-queue`. 이 이름이 주제 파일의 분야 배지와 분야별 배지 파일 이름이 됩니다. 새 분야는 `prompts/topic-generator.md`의 `## 분야`에도 설명을 넣습니다 (`scripts/test_journal.py`가 빠지면 알려 줌) |
| 주제 받는 요일 | `config.json` → `topic_days` | `mon` `tue` `wed` `thu` `fri` `sat` `sun` 중 고름. 예: 평일만 `["mon", "tue", "wed", "thu", "fri"]`. 지우면 매일 |
| 난이도 | `config.json` → `difficulty` | `초급` / `중급` / `고급` 중 하나. 예약 실행의 기본값입니다. 아래 [난이도 기준](#난이도-기준) 참고 |
| 내 경력 | `config.json` → `experience_years` | 정수 연차. `0`은 학생·취업 준비. 주제의 설명 깊이와 용어를 여기에 맞춥니다. 난이도와는 별개입니다 |
| 내 스택 | `config.json` → `stack` | 예: `["Java", "Spring Boot", "JPA/Hibernate", "MySQL", "Redis", "Kafka"]`. 주제 소재와 사례가 이 스택을 따릅니다. 버전은 적지 않아도 됩니다: 여러 버전을 두루 다루고, 버전마다 다른 기능은 "가상 스레드(Java 21+)"처럼 필요한 버전을 밝힙니다. 한 버전만 다루고 싶으면 `Java 21`처럼 적습니다 |
| AI 순서 | `config.json` → `provider_order` | 쓸 provider 이름을 우선순위대로 나열. 아래 "AI provider" 참고 |
| AI 실패 시 동작 | `config.json` → `provider_mode` | `fallback`(다음 provider로) / `single`(그대로 실패) |
| AI 모델 | `config.json` → `providers` | 각 항목의 `model` |
| 실행 시각 | `.github/workflows/daily-topic.yml` → `cron` | UTC 기준이라 KST에서 9시간을 뺍니다. 예: 07:00 KST는 `0 22 * * *` |
| 질문 스타일 | `prompts/topic-generator.md` | 프롬프트만 고치면 됩니다 |

#### 난이도 기준

난이도는 **결정 범위**로 정합니다. 제약의 단위(행 수, 쿼리 수, TPS, 커넥션 풀 크기 등)는 AI가 주제에 맞게 고릅니다. 기준 문장은 `prompts/topic-generator.md`에 있고, 개수는 `scripts/journal.py`의 `DIFFICULTY_COUNTS`에 있습니다. 바꾸려면 두 곳을 고칩니다.

| 난이도 | 결정 범위 | 제약 / 선택지 / 관점 |
|---|---|---|
| `초급` | 코드 한 곳, 설정 값 하나. 개념 하나, 트레이드오프 하나. 원인 추적·여러 컴포넌트에 걸친 문제는 넣지 않음 | 2 / 2 / 2 |
| `중급` | 서비스 하나를 운영하며 여러 선택지를 비교. 정답이 하나로 정해지지 않음 | 2~3 / 2~3 / 3 |
| `고급` | 여러 서비스에 걸침. 잘못 고르면 비용이 크고 되돌리기 어려움 | 3 / 3~4 / 3~4 |

- AI가 개수보다 적게 쓰면 다시 요청하고, 많이 쓰면 앞에서부터 잘라 씁니다.
- 팀 규모, 조직, 일정은 제약이나 관점에 넣지 않습니다. 기술 판단만 묻습니다.

| 난이도 | 예시 질문 |
|---|---|
| `초급` | 목록 API에서 연관 엔티티를 fetch join으로 가져올지 @BatchSize로 가져올지 무엇으로 정할까? / Redis 캐시 TTL을 몇 분으로 잡을지 무엇을 기준으로 정할까? |
| `중급` | 재고 차감에 비관적 락, 낙관적 락, Redis 분산 락 중 무엇을 쓸까? / Kafka 컨슈머가 같은 메시지를 두 번 받을 때 멱등 처리를 어디에 둘까? |
| `고급` | 운영 중인 단일 MySQL을 샤딩으로 옮길 때 이중 쓰기 기간의 불일치를 어떻게 다룰까? |

- 매일 예약 실행은 `config.json`의 `difficulty`를 씁니다.
- 수동 실행에서 `difficulty`를 고르면 그 주제만 해당 난이도로 만듭니다.
- 주제 파일에 적히는 난이도는 항상 요청한 값입니다. AI가 다르게 적어도 요청한 값으로 바꿉니다.

### 5. AI provider

`config.json`에서 provider 정의(`providers`)와 사용 순서(`provider_order`), 실패 시 동작(`provider_mode`)을 따로 정합니다.

```json
"provider_order": ["copilot", "gemini", "groq", "cloudflare"],
"provider_mode": "fallback",
```

**우선순위 바꾸기:** `provider_order`의 이름 순서만 바꿉니다.

- 예: Gemini를 먼저 쓰려면 `["gemini", "copilot", "groq", "cloudflare"]`.
- 목록에서 뺀 provider는 쓰지 않습니다. 예: `["copilot", "gemini"]`이면 Groq와 Cloudflare는 키가 있어도 호출하지 않습니다.
- `providers`에 없는 이름이나 중복된 이름을 쓰면 Workflow가 바로 실패합니다.
- `provider_order`를 지우면 `providers` 배열 순서를 씁니다.

**모드 고르기 (`provider_mode`)**

| 모드 | 동작 | 이럴 때 |
|---|---|---|
| `fallback` (기본) | 순서대로 시도. 키가 없으면 건너뛰고, 실패하면 다음 provider로 넘어감. 모두 실패하면 Workflow 실패 | 매일 빠짐없이 주제를 받고 싶을 때 |
| `single` | `provider_order`의 첫 번째만 사용. 키가 없거나 실패하면 다른 provider를 쓰지 않고 Workflow 실패 | 항상 같은 AI의 답만 받고 싶을 때, 특정 provider를 시험할 때 |

두 모드 모두 429(한도 초과), 5xx, 네트워크 오류는 같은 provider로 10초 뒤 한 번 더 시도합니다.

이 모드는 주제 생성(예약·수동 실행)에 적용됩니다.

**provider 정의 (`providers`)**

```json
{"name": "gemini", "url": "https://generativelanguage.googleapis.com/v1beta/openai/chat/completions", "key_env": "GEMINI_API_KEY", "model": "gemini-3.8-flash"}
```

| 키 | 의미 |
|---|---|
| `name` | 로그와 기록에 표시되는 이름 |
| `type` | 생략하면 `openai` (OpenAI 호환 `/chat/completions` API). Copilot만 `copilot-cli` |
| `url` | API 주소. `{CLOUDFLARE_ACCOUNT_ID}`처럼 `{대문자_이름}`을 쓰면 같은 이름의 환경 변수 값으로 채워짐 |
| `key_env` | API 키를 담은 환경 변수 이름 |
| `model` | 모델 ID. 모델이 폐기되어 `HTTP 404`가 나면 여기만 바꿉니다 |

**fallback 규칙 (자세히)**

- `key_env`의 값이 비어 있으면 건너뜁니다.
- 429(한도 초과), 5xx, 네트워크 오류는 10초 뒤 한 번 더 시도하고, 그래도 실패하면 다음 provider로 넘어갑니다.
- 그 밖의 오류(잘못된 키, 없는 모델 등)는 바로 다음 provider로 넘어갑니다.
- 모두 실패하면 provider별 원인을 출력하고 Workflow가 실패합니다.

**Copilot 참고**

- 기본 순서에서 Copilot이 첫 번째라 **매일 주제 생성에 저장소 소유자의 Copilot 사용량이 쓰입니다.** 아끼려면 `provider_order`에서 Copilot을 뒤로 옮깁니다.
- Workflow의 기본 `GITHUB_TOKEN`으로 Copilot CLI를 실행합니다. 개인 저장소에서는 **저장소 소유자의 Copilot 사용량(AI Credits)이 차감**됩니다. IDE에서 쓰는 Copilot과 같은 한도를 나눠 씁니다.
- Copilot Free 플랜은 모델을 고를 수 없어 `"model": "auto"`만 동작합니다. 유료 플랜은 [Copilot CLI 문서](https://docs.github.com/en/copilot/reference/copilot-cli-reference/cli-command-reference)의 지원 모델 ID를 지정할 수 있습니다.
- 실행할 때마다 CLI를 내려받아 실행하므로 주제 생성이 1~2분 더 걸릴 수 있습니다.
- CLI는 빈 임시 폴더에서 다른 AI 키 없이 실행되고, 도구 사용 권한을 주지 않습니다.

**다른 OpenAI 호환 provider 추가하기** (예: OpenRouter)

1. provider에서 API 키를 발급받아 Secret으로 등록합니다. 예: `OPENROUTER_API_KEY`.
2. `.github/workflows/daily-topic.yml`의 `Generate topic` 단계 `env:`에 한 줄 추가합니다.
   ```yaml
   OPENROUTER_API_KEY: ${{ secrets.OPENROUTER_API_KEY }}
   ```
3. `config.json`의 `providers`에 항목을 추가합니다.
   ```json
   {"name": "openrouter", "url": "https://openrouter.ai/api/v1/chat/completions", "key_env": "OPENROUTER_API_KEY", "model": "<모델 ID>"}
   ```
4. `provider_order`의 원하는 위치에 `"openrouter"`를 넣습니다. 넣지 않으면 정의만 있고 호출되지 않습니다.

URL과 모델 ID는 각 provider의 공식 문서에서 확인합니다.

### 6. GitHub 프로필에 카드 달기

체크리스트에서 체크한 주제를 모아 카드와 배지로 만듭니다. 프로필 README(`<사용자명>/<사용자명>` 저장소)에 넣으면 어떤 주제를 고민해 왔는지 보여줄 수 있습니다.

**모든 종류를 실제 모습으로 보고 코드를 복사하려면 [BADGES.md](BADGES.md)를 엽니다.**

#### 고를 수 있는 것

| 종류 | 내용 | 파일 |
|---|---|---|
| 전체 카드 | 숫자 4개(고민 완료·주 연속·받은 주제·남은 주제) + 분야 + 최근 고민 | `stats/card-<테마>.svg` |
| 컴팩트 카드 | 숫자 4개 + 분야 | `stats/card-compact-<테마>.svg` |
| 최근 고민 카드 | 최근 고민 목록 | `stats/card-recent-<테마>.svg` |
| shields.io 배지 | 고민 완료, 주 연속, 받은 주제, 남은 주제, 분야별 개수 | `stats/badge-*.json` |

- 카드 테마: `dark`, `light`, `dimmed`(GitHub Dark Dimmed 톤), `nord`, `mono`(흑백). `<picture>`로 dark/light를 묶으면 보는 사람의 GitHub 테마에 맞춰 바뀝니다.
- 배지 스타일: `flat`, `flat-square`, `for-the-badge`, `plastic`. URL의 `style=` 값만 바꾸면 됩니다.
- 분야별 배지는 `config.json`의 모든 분야에 만들어집니다. 완료가 없는 분야는 0으로 보입니다. 분야 이름으로 `total`, `streak`, `received`, `left`는 쓸 수 없습니다 (같은 이름의 배지 파일과 겹침).
- 예전 `badge-comments.json`(내 댓글), `badge-turns.json`(평균 토론 턴)은 토론 기능과 함께 없어졌습니다. 프로필에 달아 두었다면 지웁니다.

#### 숫자의 뜻

| 항목 | 기준 |
|---|---|
| 고민 완료 | `CHECKLIST.md`에서 체크(`[x]`)하고 완료일이 붙은 주제 수 |
| 완료일 | 줄 끝의 `· 완료 YYYY-MM-DD`. 체크를 push한 날(KST)에 자동으로 붙습니다 |
| 주 연속 | 완료일이 있는 주(월~일)가 끊기지 않고 이어진 수. 이번 주에 아직 완료가 없어도 주가 끝날 때까지는 지난주까지의 기록을 유지합니다 |
| 받은 주제 | `topics/`의 주제 파일 수 |
| 남은 주제 | 받은 주제 − 고민 완료 (아직 체크하지 않은 주제) |
| 분야 | 완료한 주제의 첫 번째 분야(대표 분야) 기준 개수. 카드에는 많은 순으로 상위 5개 |
| 최근 고민 | 완료일이 최근인 주제 5개 (완료일 · 분야 · 제목) |

주 연속 예: 지난주와 그 전주에 하나씩 완료했다면, 이번 주 수요일에는 아직 완료가 없어도 `2`입니다. 이번 주가 완료 없이 끝나면 다음 주 월요일에 `0`이 됩니다.

#### 갱신 시점

`scripts/card.py`가 먼저 `CHECKLIST.md`에 새 주제 줄과 완료일을 반영하고, 카드, 배지 데이터, `BADGES.md`, 주제 색인(`topics/README.md`), 웹 페이지 홈(`docs/index.md`)을 한꺼번에 다시 만듭니다. 실행되는 때:

- 매일 예약 실행 (주제를 만들지 않고 건너뛴 날에도 주 연속이 날짜에 맞게 바뀝니다)
- 수동 실행으로 주제를 만들 때
- `CHECKLIST.md`를 고쳐 push할 때

`BADGES.md`, `stats/`, `topics/README.md`, `docs/index.md`는 자동 생성 파일이라 직접 고치면 다음 실행 때 덮어씌워집니다. 테마나 레이아웃을 바꾸려면 `scripts/card.py`를 고칩니다.

#### 붙여넣기 예시

전체 카드를 자동 테마로 넣는 코드입니다. `Duskafka/personal-engineering-journal`은 자기 저장소 경로로 바꿉니다. 다른 종류의 코드는 [BADGES.md](BADGES.md)에 있습니다.

```html
<a href="https://github.com/Duskafka/personal-engineering-journal">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="https://raw.githubusercontent.com/Duskafka/personal-engineering-journal/main/stats/card-dark.svg">
    <img src="https://raw.githubusercontent.com/Duskafka/personal-engineering-journal/main/stats/card-light.svg" alt="Engineering Journal: 완료한 고민, 주 연속 기록, 최근 고민">
  </picture>
</a>
```

#### 한계

- GitHub는 README 이미지를 캐시합니다. 갱신된 카드가 프로필에 보이기까지 몇 분 걸릴 수 있고, shields.io 배지는 최대 1시간 걸립니다.
- 카드는 이미지 한 장이라 어디를 눌러도 이 저장소로 이동합니다. 제목마다 다른 링크를 걸 수는 없습니다.
- 긴 제목과 분야 이름은 `…`로 잘립니다.
- 카드 글꼴은 보는 사람의 기기에 있는 글꼴(Segoe UI, Apple SD Gothic Neo, Noto Sans KR 순)을 씁니다.

#### 주제 색인

[`topics/README.md`](topics/README.md)에 지금까지 받은 모든 주제가 정리됩니다. GitHub에서 `topics/` 폴더를 열면 바로 보입니다.

- 맨 위 요약: 완료 · 남음 · 주 연속
- 분야(대표 분야)별 표, `config.json`의 분야 순서. 설정에서 뺀 분야의 주제는 맨 아래에 남습니다.
- 각 줄: 날짜 · 주제(파일 링크) · 난이도 · 상태(`완료 MM-DD` 또는 `남음`)
- 받은 날짜 순 전체 목록과 체크는 [`CHECKLIST.md`](CHECKLIST.md)에 있습니다.

#### 웹 페이지 (GitHub Pages)

색인을 웹 페이지 홈으로도 공개합니다. 주소는 `https://<사용자명>.github.io/<저장소 이름>/`입니다. 이 저장소는 https://duskafka.github.io/personal-engineering-journal/ 입니다.

처음 한 번 켭니다.

1. 저장소 `Settings → Pages`를 엽니다.
2. `Build and deployment`의 Source를 `Deploy from a branch`로 둡니다.
3. Branch를 `main`, 폴더를 `/docs`로 고르고 `Save`를 누릅니다.
4. 1~2분 뒤 위 주소에서 카드와 주제 색인이 보입니다.

- 홈 한 장만 만들고, 주제 제목을 누르면 GitHub의 주제 파일로 이동합니다. GitHub Pages의 기본 빌드(Jekyll)는 글 안의 `{% ... %}`, `{{ ... }}`를 템플릿 문법으로 처리해서, 주제나 예전 토론 기록에 그런 코드(Helm, GitHub Actions 등)가 들어가면 페이지가 깨지기 때문입니다.
- 테마는 GitHub Pages 기본 지원 테마 `minima`(라이트)입니다. 사이트 이름과 설명은 `docs/_config.yml`에서 바꿉니다.
- 커밋마다 GitHub가 자동으로 다시 빌드하므로 별도 Workflow가 없습니다.

### 7. 로컬에서 확인하기

Python 3.11 이상이면 설치할 것이 없습니다.

```bash
# 로직 self-check (네트워크 사용 안 함)
python scripts/test_journal.py
python scripts/test_card.py
python scripts/test_setup.py

# CHECKLIST.md 반영(새 주제 줄, 완료일) 후 생성 → stats/, BADGES.md, topics/README.md, docs/index.md
python scripts/card.py
```

실제 AI 호출까지 확인하려면 키를 환경 변수로 주고 실행합니다. `topics/` 아래에 실제 파일이 생기므로 확인 후 지우거나 커밋합니다(`card.py`를 실행하면 `CHECKLIST.md`에도 줄이 생깁니다). Copilot은 Actions 전용이라 로컬에서는 건너뜁니다. `provider_mode`가 `single`이고 Copilot이 첫 번째면 로컬 실행은 항상 실패하니, 로컬에서 시험할 때는 키가 있는 provider를 `provider_order` 맨 앞에 둡니다.

```powershell
# PowerShell
$env:GEMINI_API_KEY = "<키>"
python scripts/journal.py topic
```

```bash
# bash
GEMINI_API_KEY="<키>" python scripts/journal.py topic
```

### 8. 문제 해결

| 증상 | 확인할 것 |
|---|---|
| 아침에 주제가 안 생김 | `Actions` 탭에서 실행 여부 확인. 실행됐다면 로그의 `Skipping scheduled topic:` 줄에 이유(요일, 이미 있음)가 나옵니다. GitHub 예약 실행은 지연될 수 있으니 급하면 수동 실행 |
| 체크했는데 완료일이 안 붙음 | `main`에 push했는지, 줄이 `- [x] 날짜 · [제목](topics/...md)` 모양인지(링크를 고치지 않았는지) 확인. `Actions` 탭의 `Checklist` 실행 결과 확인 |
| 지운 줄이 다시 생김 | 주제 파일이 남아 있으면 다음 실행 때 맨 아래에 다시 추가됩니다. 주제를 빼려면 주제 파일을 지움 |
| `Ignoring bad completion date` | 줄 끝 완료일이 실제 날짜가 아님(예: `2026-13-40`). 날짜를 고치거나 지우고 push하면 그날 날짜가 붙음 |
| `All providers failed` | 아래 줄에 provider별 원인이 나옵니다. `skipped`는 Secret 미등록, `HTTP 401/403`은 잘못된 키, `HTTP 429`는 한도 초과 |
| `All providers failed (provider_mode: single)` | single 모드라 첫 번째 provider만 시도했습니다. 그 provider를 고치거나 `provider_mode`를 `fallback`으로 바꿈 |
| `unknown provider in provider_order` | `provider_order`의 이름이 `providers`의 `name`과 다름. 철자 확인 |
| `difficulty ... must be one of` | `config.json`의 `difficulty`나 수동 입력이 `초급`/`중급`/`고급`이 아님 |
| `HTTP 404` | 모델 이름 폐기. `config.json`의 해당 provider `model`을 현재 모델로 변경 |
| `copilot: exit ...` | GitHub 계정의 Copilot 활성화 여부와 남은 사용량 확인 |
| `Unknown category` | 수동 입력한 `category`가 `config.json`에 없음 |
| `No valid topic returned` | AI가 두 번 모두 주제 형식(JSON)을 지키지 않음. 다시 수동 실행 |
| push 실패 | 브랜치 보호 규칙이 봇 커밋을 막는지 확인. AI가 쓰는 사이 내 push와 겹쳤다면 다시 수동 실행 |
| 프로필 카드가 안 바뀜 | 이미지 캐시 때문에 몇 분 기다림. `stats/` 커밋이 있는지 확인 |
| 웹 페이지가 404 | `Settings → Pages`가 켜져 있고 폴더가 `/docs`인지 확인 |
| 웹 페이지가 예전 내용 | Pages 빌드에 1~2분 걸림. `Actions` 탭의 `pages build and deployment` 실행 결과 확인 |
| `clashes with badge-...json` | 분야 이름이 `total`/`streak`/`received`/`left`임. `config.json`에서 다른 이름으로 바꿈 |
| Setup이 `템플릿으로 만든 복사본이 아니라서` 실패 | 정상입니다. Setup은 `Use this template`로 만든 저장소에서만 기록을 지웁니다 |
| Release가 안 만들어짐 | `CHANGELOG.md`에 태그와 같은 버전의 `## [x.y.z]` 섹션이 있는지, `Actions`의 `Release` 실행 결과 확인 |

## 내 저장소로 시작하기 (템플릿)

친구나 다른 사람이 같은 방식으로 자기 저널을 운영할 수 있습니다. 각자 자기 저장소에서 자기 Copilot·API 키로 동작합니다.

**저장소 주인이 한 번 할 일**

`Settings → General`에서 `Template repository`에 체크합니다. 저장소 첫 화면에 `Use this template` 버튼이 생깁니다.

**새로 시작하는 사람이 할 일**

1. 이 저장소의 `Use this template → Create a new repository`를 누릅니다. 공개(Public) 저장소로 만듭니다.
2. **가장 먼저** 새 저장소의 `Actions → Setup → Run workflow`에서 `confirm`에 `reset`을 입력하고 실행합니다. 템플릿에 들어 있던 원래 주인의 주제 기록과 체크리스트가 지워지고, README 링크와 카드·배지·색인·웹 페이지가 새 저장소에 맞게 다시 만들어집니다.
3. AI를 준비합니다. 기본 순서는 Copilot이 먼저라, GitHub 계정에 Copilot이 켜져 있으면 키 없이 동작합니다. 다른 provider를 쓰려면 위 [1. 처음 설정](#1-처음-설정-한-번만)처럼 Secret을 등록합니다.
4. 필요하면 `config.json`에서 분야, 난이도, 요일을 바꿉니다. 분야를 바꾸면 `prompts/topic-generator.md`의 분야 설명도 바꿉니다.
5. [웹 페이지](#웹-페이지-github-pages)와 [프로필 카드](#6-github-프로필에-카드-달기)를 원하면 켭니다.

- Setup은 `topics/`의 주제 파일, `CHECKLIST.md`, `README.md`의 저장소 주소, 자동 생성 파일만 바꿉니다. `config.json`, `prompts/`, Workflow는 그대로 둡니다.
- Setup 전에 다음 날 예약 실행이 먼저 돌면 원래 주인의 기록과 섞입니다. 저장소를 만들자마자 Setup을 실행합니다.
- 템플릿으로 만든 복사본에서만 실행됩니다. 원본 저장소에서 실행하면 아무것도 지우지 않고 실패합니다. `reset`을 입력하지 않아도 실패합니다.

## 버전과 변경 기록

변경 사항은 [CHANGELOG.md](CHANGELOG.md)에 버전별로 적습니다. 새 버전을 낼 때:

1. `CHANGELOG.md` 맨 위에 `## [x.y.z] - YYYY-MM-DD` 섹션을 추가하고 커밋합니다.
2. `git tag vx.y.z` 후 `git push origin vx.y.z`로 태그를 push합니다.
3. `Release` Workflow가 그 섹션 내용으로 GitHub Release를 만듭니다.

## 구성

```text
.github/workflows/
├── daily-topic.yml     # 예약·수동 실행으로 주제 생성, CHECKLIST.md에 줄 추가
├── checklist.yml       # CHECKLIST.md push 시 완료일 도장, 카드·색인 갱신
├── setup.yml           # 템플릿 복사본 초기화 (한 번)
└── release.yml         # v* 태그 push 시 GitHub Release 생성
scripts/
├── journal.py          # AI 호출(fallback), 주제 파일 작성, 체크리스트 sync (Python 표준 라이브러리만 사용)
├── card.py             # 체크리스트 반영 후 카드 SVG, 배지 데이터, BADGES.md, 주제 색인, 웹 페이지 홈 생성
├── setup.py            # 템플릿 복사본 초기화 (setup.yml이 실행)
├── release_notes.py    # CHANGELOG에서 Release 본문 추출 (release.yml이 실행)
├── test_journal.py     # self-check
├── test_card.py        # self-check
└── test_setup.py       # self-check
prompts/
└── topic-generator.md  # 주제 생성 프롬프트
config.json             # 관심 분야(영어), 난이도, 경력·스택, 요일, AI provider 순서·모드
CHECKLIST.md            # 받은 주제 체크리스트 (내가 체크, 봇이 줄 추가·완료일 도장)
topics/                 # 생성된 주제 (2026-12-13 이전 주제는 토론 기록 포함)
topics/README.md        # 주제 색인 (자동 생성)
stats/                  # 프로필 카드와 배지 데이터 (자동 생성)
BADGES.md               # 카드·배지 갤러리 (자동 생성)
CHANGELOG.md            # 버전별 변경 기록
docs/
├── _config.yml         # GitHub Pages 설정 (minima 테마)
└── index.md            # 웹 페이지 홈 (자동 생성)
```

외부 Python 패키지가 없습니다. 커밋과 push는 Workflow의 `git`이, AI 호출은 `urllib`(Copilot만 `npx @github/copilot`)가 담당합니다.

## 범위

한 사람이 자기 저장소에서 쓰는 도구입니다. 함께 쓰고 싶은 사람은 [템플릿](#내-저장소로-시작하기-템플릿)으로 각자 저장소를 만듭니다. 별도 서버, 데이터베이스, 로그인, 자체 UI는 만들지 않습니다. 한 달 사용 후 필요성이 확인된 기능만 추가합니다.
