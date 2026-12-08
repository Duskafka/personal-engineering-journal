# Personal Engineering Journal

개발자로서 마주하는 기술적 질문을 매일 하나씩 고민하고, 그 사고 과정을 공개적으로 기록하는 저장소입니다.

매일 아침 AI가 정답이 하나로 정해지지 않는 기술 질문을 GitHub Issue로 던집니다. 저는 Issue 댓글로 생각을 쓰고, AI는 결론 대신 반론과 후속 질문만 돌려줍니다. Issue를 닫으면 토론 전체가 `topics/` 아래 Markdown 파일로 정리되어 커밋됩니다.

- 진행 중인 고민: [`topic` 라벨이 붙은 열린 Issue](../../issues?q=is%3Aissue+label%3Atopic+is%3Aopen)
- 분야별 보기: [Labels](../../labels)에서 `database`, `distributed-systems` 같은 분야 라벨을 고르면 해당 분야의 고민만 모아 볼 수 있습니다.
- 정리된 기록: [`topics/`](topics/)

## 동작 방식

```text
매일 08:00 KST (또는 수동 실행)
  └─ daily-topic.yml
       ├─ AI로 주제 생성 (config.json 분야 순환, 최근 주제와 중복 회피)
       ├─ topics/YYYY/MM/YYYY-MM-DD-slug.md 커밋
       └─ Issue 생성: topic 라벨 + AI가 config 목록에서 고른 분야 라벨 1~3개

내가 Issue에 댓글 작성
  └─ discussion.yml (reply)
       └─ AI가 반론·후속 질문으로 답글 (결론은 내지 않음)

내가 Issue Close
  └─ discussion.yml (archive)
       └─ 토론 전체를 주제 파일의 "토론 기록" 섹션으로 커밋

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
   - `Issues` 탭에 `topic` 라벨과 분야 라벨이 붙은 Issue가 생겼는가? 주제 본문 바로 아래에 주제를 만든 AI가 `— copilot/auto`처럼 표시됩니다.
3. 그 Issue에 아무 댓글이나 달고 1분 안에 AI 답글이 오는지 확인합니다. 답글 끝에 답한 모델 이름이 붙습니다.

이후에는 매일 08:00 KST 전후로 자동 실행됩니다.

> 알림이 오지 않으면 저장소 상단 `Watch → All Activity`(또는 `Custom → Issues`)로 바꿉니다.
>
> 기본 브랜치에 "Pull Request 필수" 같은 보호 규칙을 걸면 봇의 커밋이 막힙니다. 보호 규칙을 쓴다면 `github-actions`를 예외로 허용합니다.

### 2. 매일 사용하기

1. **Issue 확인.** 아침에 새 Issue 알림이 옵니다.
2. **토론 전 생각 쓰기.** 첫 댓글에 찾아보기 전 지금 아는 것만으로 내 생각을 씁니다.
3. **반론에 답하기.** AI가 반례와 후속 질문으로 답합니다. 반박하거나, 조사한 내용과 참고 자료를 댓글로 이어 씁니다.
4. **최종 생각 쓰고 Close.** 마지막 댓글에 다음을 쓰고 Issue를 닫습니다.
   - 최종 생각
   - 처음 생각과 달라진 점
   - 아직 해결하지 못한 질문
5. **기록 확인.** 몇십 초 뒤 해당 주제 파일에 `## 토론 기록` 섹션이 커밋됩니다.

하루에 끝내지 않아도 됩니다. Issue를 열어 둔 채 며칠에 걸쳐 이어가도 됩니다. 다시 열었다가 닫으면 기록이 최신 내용으로 다시 정리됩니다.

> AI는 **저장소 소유자의 댓글에만** 답합니다. 다른 사람이 댓글을 달아도 실행되지 않고, 기록에도 포함되지 않습니다.
>
> 댓글은 공개되고 AI provider로 전송됩니다. 무료 등급은 입력을 서비스 개선에 쓸 수 있습니다. 회사 내부 정보나 개인정보는 쓰지 않습니다.

### 3. 원하는 주제 바로 받기

`Actions → Daily Topic → Run workflow`에서 입력값을 채워 실행합니다. 모두 비워 두거나 기본값으로 둬도 됩니다.

| 입력 | 설명 | 예시 |
|---|---|---|
| `category` | `config.json`의 분야 이름 중 하나. 목록에 없으면 실패합니다 | `database` |
| `keyword` | 함께 고려할 자유 키워드. 목록에 없는 주제는 여기에 씁니다 | `낙관적 락` |
| `difficulty` | 이번 주제의 난이도. `config`는 `config.json`의 `difficulty`를 씁니다. [난이도 기준](#난이도-기준) 참고 | `고급` |

수동 실행은 같은 날 이미 주제가 있어도 새 주제를 만듭니다. 예약 실행은 그날 주제가 있으면 건너뜁니다.

### 4. 설정 바꾸기

| 바꿀 것 | 위치 | 방법 |
|---|---|---|
| 관심 분야 | `config.json` → `categories` | 영어 소문자 kebab-case로 추가·삭제. 예: `message-queue`. 이 이름이 그대로 Issue 라벨이 되고, 처음 쓰일 때 라벨이 자동 생성됩니다 |
| 난이도 | `config.json` → `difficulty` | `초급` / `중급` / `고급` 중 하나. 예약 실행의 기본값입니다. 아래 [난이도 기준](#난이도-기준) 참고 |
| AI 순서 | `config.json` → `provider_order` | 쓸 provider 이름을 우선순위대로 나열. 아래 "AI provider" 참고 |
| AI 실패 시 동작 | `config.json` → `provider_mode` | `fallback`(다음 provider로) / `single`(그대로 실패) |
| AI 모델 | `config.json` → `providers` | 각 항목의 `model` |
| 실행 시각 | `.github/workflows/daily-topic.yml` → `cron` | UTC 기준이라 KST에서 9시간을 뺍니다. 예: 07:00 KST는 `0 22 * * *` |
| 질문 스타일 | `prompts/topic-generator.md` | 프롬프트만 고치면 됩니다 |
| 토론 스타일 | `prompts/discussion.md` | 프롬프트만 고치면 됩니다 |

분야를 목록에서 빼도 기존 라벨과 과거 Issue의 라벨은 남습니다. 필요하면 `Issues → Labels`에서 직접 지웁니다.

#### 난이도 기준

AI는 아래 기준에 맞춰 질문의 범위와 제약을 정합니다. 같은 기준이 `prompts/topic-generator.md`에도 들어 있어, 기준을 바꾸려면 그 파일을 고칩니다.

| 난이도 | 기준 | 예시 질문 (database) | 예시 질문 (network) |
|---|---|---|---|
| `초급` | 하나의 개념을 구체적인 코드나 업무 상황에 적용. 트레이드오프는 하나. 1~2년차가 실무에서 바로 마주칠 수준 | 조회가 느린 테이블에 인덱스를 추가하면 어떤 경우에 오히려 쓰기 성능이 나빠질까? | API 호출 타임아웃을 몇 초로 잡을지 정할 때 무엇을 기준으로 삼아야 할까? |
| `중급` | 운영 제약(트래픽, 정합성, 팀 상황 등) 아래에서 여러 선택지를 비교. 정답이 하나로 정해지지 않음 | 읽기 성능을 위해 비정규화를 도입할 때 정합성을 어디까지 포기하고 무엇으로 보완할까? | 서비스 간 통신에서 재시도와 서킷 브레이커를 함께 쓸 때 재시도 폭주를 어떻게 막을까? |
| `고급` | 규모, 장애, 조직, 마이그레이션 같은 제약이 겹침. 잘못 고르면 비용이 크고 되돌리기 어려운 설계 판단 | 서비스 중단 없이 단일 DB를 샤딩으로 옮길 때 이중 쓰기 기간의 불일치를 누가, 어떻게 책임질까? | 멀티 리전 장애 조치에서 DNS 기반 전환과 애니캐스트 중 무엇을 택하고, 전환 중 끊기는 연결은 어떻게 다룰까? |

- 매일 예약 실행은 `config.json`의 `difficulty`를 씁니다.
- 수동 실행에서 `difficulty`를 고르면 그 주제만 해당 난이도로 만듭니다.
- 주제 파일과 Issue에 적히는 난이도는 항상 요청한 값입니다. AI가 다르게 적어도 요청한 값으로 바꿉니다.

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

이 모드는 매일 주제 생성과 댓글 답글에 똑같이 적용됩니다.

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

- 기본 순서에서 Copilot이 첫 번째라 **매일 주제 생성과 모든 댓글 답글에 저장소 소유자의 Copilot 사용량이 쓰입니다.** 아끼려면 `provider_order`에서 Copilot을 뒤로 옮깁니다.
- Workflow의 기본 `GITHUB_TOKEN`으로 Copilot CLI를 실행합니다. 개인 저장소에서는 **저장소 소유자의 Copilot 사용량(AI Credits)이 차감**됩니다. IDE에서 쓰는 Copilot과 같은 한도를 나눠 씁니다.
- Copilot Free 플랜은 모델을 고를 수 없어 `"model": "auto"`만 동작합니다. 유료 플랜은 [Copilot CLI 문서](https://docs.github.com/en/copilot/reference/copilot-cli-reference/cli-command-reference)의 지원 모델 ID를 지정할 수 있습니다.
- 실행할 때마다 CLI를 내려받아 실행하므로 Copilot의 답은 1~2분 늦어질 수 있습니다.
- CLI는 빈 임시 폴더에서 다른 AI 키 없이 실행되고, 도구 사용 권한을 주지 않습니다.

**다른 OpenAI 호환 provider 추가하기** (예: OpenRouter)

1. provider에서 API 키를 발급받아 Secret으로 등록합니다. 예: `OPENROUTER_API_KEY`.
2. `.github/workflows/daily-topic.yml`의 `Generate topic` 단계와 `.github/workflows/discussion.yml`의 `Reply with AI` 단계 `env:`에 한 줄씩 추가합니다.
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

Close해서 기록까지 정리된 주제를 모아 카드와 배지로 만듭니다. 프로필 README(`<사용자명>/<사용자명>` 저장소)에 넣으면 어떤 주제를 고민해 왔는지 보여줄 수 있습니다.

**모든 종류를 실제 모습으로 보고 코드를 복사하려면 [BADGES.md](BADGES.md)를 엽니다.**

#### 고를 수 있는 것

| 종류 | 내용 | 파일 |
|---|---|---|
| 전체 카드 | 숫자 + 분야 + 최근 고민 | `stats/card-<테마>.svg` |
| 컴팩트 카드 | 숫자 + 분야 | `stats/card-compact-<테마>.svg` |
| 최근 고민 카드 | 최근 고민 목록 | `stats/card-recent-<테마>.svg` |
| shields.io 배지 | 고민 완료, 주 연속, 분야별 개수 | `stats/badge-*.json` |

- 카드 테마: `dark`, `light`, `dimmed`(GitHub Dark Dimmed 톤), `nord`, `mono`(흑백). `<picture>`로 dark/light를 묶으면 보는 사람의 GitHub 테마에 맞춰 바뀝니다.
- 배지 스타일: `flat`, `flat-square`, `for-the-badge`, `plastic`. URL의 `style=` 값만 바꾸면 됩니다.
- 분야별 배지는 `config.json`의 모든 분야에 만들어집니다. 완료가 없는 분야는 0으로 보입니다.

#### 숫자의 뜻

| 항목 | 기준 |
|---|---|
| 고민 완료 | Close되어 주제 파일에 `## 토론 기록`이 붙은 주제 수. 열린 Issue는 세지 않습니다 |
| 완료일 | Issue를 Close한 날(KST). 기록에 `> 완료: YYYY-MM-DD` 줄로 남습니다. 이 줄이 없는 예전 기록은 주제 날짜를 씁니다 |
| 주 연속 | 완료일이 있는 주(월~일)가 끊기지 않고 이어진 수. 이번 주에 아직 완료가 없어도 주가 끝날 때까지는 지난주까지의 기록을 유지합니다 |
| 분야 | 주제의 첫 번째 분야(대표 라벨) 기준 개수. 카드에는 많은 순으로 상위 5개 |
| 최근 고민 | 완료일이 최근인 주제 5개 (완료일 · 분야 · 제목) |

주 연속 예: 지난주와 그 전주에 하나씩 완료했다면, 이번 주 수요일에는 아직 완료가 없어도 `2`입니다. 이번 주가 완료 없이 끝나면 다음 주 월요일에 `0`이 됩니다.

#### 갱신 시점

`scripts/card.py`가 카드, 배지 데이터, `BADGES.md`를 한꺼번에 다시 만듭니다. 실행되는 때:

- 매일 주제를 만들 때 (완료가 없는 날에도 주 연속이 날짜에 맞게 바뀝니다)
- `topic` Issue를 Close할 때

`BADGES.md`와 `stats/`는 자동 생성 파일이라 직접 고치면 다음 실행 때 덮어씌워집니다. 테마나 레이아웃을 바꾸려면 `scripts/card.py`를 고칩니다.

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

### 7. 로컬에서 확인하기

Python 3.11 이상이면 설치할 것이 없습니다.

```bash
# 로직 self-check (네트워크 사용 안 함)
python scripts/test_journal.py
python scripts/test_card.py

# 현재 topics/ 기준으로 카드·배지 생성 → stats/, BADGES.md
python scripts/card.py
```

실제 AI 호출까지 확인하려면 키를 환경 변수로 주고 실행합니다. `topics/` 아래에 실제 파일이 생기므로 확인 후 지우거나 커밋합니다. Copilot은 Actions 전용이라 로컬에서는 건너뜁니다. `provider_mode`가 `single`이고 Copilot이 첫 번째면 로컬 실행은 항상 실패하니, 로컬에서 시험할 때는 키가 있는 provider를 `provider_order` 맨 앞에 둡니다.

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
| 아침에 Issue가 안 옴 | `Actions` 탭에서 실행 여부 확인. GitHub 예약 실행은 지연될 수 있으니 수동 실행 |
| `All providers failed` | 아래 줄에 provider별 원인이 나옵니다. `skipped`는 Secret 미등록, `HTTP 401/403`은 잘못된 키, `HTTP 429`는 한도 초과 |
| `All providers failed (provider_mode: single)` | single 모드라 첫 번째 provider만 시도했습니다. 그 provider를 고치거나 `provider_mode`를 `fallback`으로 바꿈 |
| `unknown provider in provider_order` | `provider_order`의 이름이 `providers`의 `name`과 다름. 철자 확인 |
| `difficulty ... must be one of` | `config.json`의 `difficulty`나 수동 입력이 `초급`/`중급`/`고급`이 아님 |
| `HTTP 404` | 모델 이름 폐기. `config.json`의 해당 provider `model`을 현재 모델로 변경 |
| `copilot: exit ...` | GitHub 계정의 Copilot 활성화 여부와 남은 사용량 확인 |
| `Unknown category` | 수동 입력한 `category`가 `config.json`에 없음 |
| 댓글에 답글이 안 옴 | 저장소 소유자 계정으로 댓글을 달았는지, Issue에 `topic` 라벨이 있는지, Issue가 열려 있는지 확인 |
| push 실패 | 브랜치 보호 규칙이 봇 커밋을 막는지 확인 |
| 프로필 카드가 안 바뀜 | 이미지 캐시 때문에 몇 분 기다림. `stats/` 커밋이 있는지 확인 |

## 구성

```text
.github/workflows/
├── daily-topic.yml     # 예약 + 수동 주제 생성
└── discussion.yml      # 댓글 답글, Close 시 기록 정리
scripts/
├── journal.py          # AI 호출(fallback)과 텍스트 처리 (Python 표준 라이브러리만 사용)
├── card.py             # 프로필 카드 SVG, 배지 데이터, BADGES.md 생성
├── test_journal.py     # self-check
└── test_card.py        # self-check
prompts/
├── topic-generator.md  # 주제 생성 프롬프트
└── discussion.md       # 토론 상대 프롬프트
config.json             # 관심 분야(영어, Issue 라벨로 사용), 난이도, AI provider 순서·모드
topics/                 # 생성된 주제와 토론 기록
stats/                  # 프로필 카드와 배지 데이터 (자동 생성)
BADGES.md               # 카드·배지 갤러리 (자동 생성)
```

외부 Python 패키지가 없습니다. GitHub I/O는 Runner에 설치된 `gh` CLI가, AI 호출은 `urllib`(Copilot만 `npx @github/copilot`)가 담당합니다.

## 범위

지금은 혼자 쓰는 도구입니다. 별도 서버, 데이터베이스, 로그인, 자체 UI는 만들지 않습니다. 한 달 사용 후 필요성이 확인된 기능만 추가합니다.
